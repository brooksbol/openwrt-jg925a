#!/usr/bin/env python3
"""Offline artifact inspection. Run on a Linux builder; output stays with inputs.
This reads firmware bytes; it neither executes a kernel nor accesses a device.
"""
import argparse, hashlib, json, pathlib, re, stat, struct, subprocess, tempfile

def digest(data): return hashlib.sha256(data).hexdigest()
def private_key_payload(data):
    return bool(re.search(rb'-----BEGIN (?:OPENSSH |EC |RSA |DSA |ENCRYPTED )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/=]{32,}',data))
def require(ok, why):
    if not ok: raise SystemExit(why)
def unpack7z(data, folder, name, tool):
    start=data.find(b"7z\xbc\xaf\x27\x1c")
    require(start>=0 and start+32<=len(data),'Missing 7z payload')
    offset,size=struct.unpack_from('<QQ',data,start+12)
    end=start+32+offset+size
    require(end<=len(data),'Truncated 7z container')
    payload=folder/(name+'.7z');payload.write_bytes(data[start:end])
    return subprocess.run([str(tool),'x','-so',str(payload)],capture_output=True,check=True).stdout

def vfs_kernel(data):
    # Read only the exact mkh3cvfs single-kernel layout; never write flash/VFS.
    require(len(data)>=3072 and struct.unpack_from('>I',data)[0]==0x10000400,'Unexpected VFS geometry')
    def block_offset(block):return 65536*(block//63)+1024*(1+block%63)
    root=block_offset(0)
    require(struct.unpack_from('>I',data,root+28)[0]==1,'Unexpected VFS root directory')
    entry=block_offset(1)
    require(data[entry]==0x3f and data[entry+32:entry+128].split(b'\0',1)[0]==b'openwrt-kernel.bin','Unexpected VFS kernel entry')
    length=struct.unpack_from('>I',data,entry+16)[0]
    block=struct.unpack_from('>I',data,entry+28)[0]
    require(0<length<=len(data),'Invalid VFS kernel length')
    remaining=length;seen=set();chunks=[];previous=None
    while remaining:
        require(block>=2 and block not in seen,'Invalid/cyclic VFS chain')
        seen.add(block);fat=65536*(block//63)+8*(block%63);start=block_offset(block);size=min(1024,remaining)
        require(fat+8<=len(data) and start+size<=len(data),'VFS block outside kernel region')
        prev,next_block=struct.unpack_from('>II',data,fat)
        require(prev>>24==0x3f and (previous is None or prev&0xffffff==previous),'Invalid VFS block linkage')
        chunks.append(data[start:start+size]);remaining-=size;previous=block;block=next_block&0xffffff
    require(block==0xffffff,'Unexpected VFS chain tail')
    return b''.join(chunks)

def cpio(data):
    # Locate a complete embedded newc archive, without extracting paths to disk.
    start=0
    while True:
        start=data.find(b'070701',start)
        require(start>=0,'No complete embedded newc archive')
        buf=data[start:]; pos=0; files={}
        try:
            while True:
                require(buf[pos:pos+6]==b'070701','bad newc magic')
                fields=[int(buf[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
                mode,size,namesize=fields[1],fields[6],fields[11]
                require(0<namesize<4096,'bad newc name')
                name=buf[pos+110:pos+110+namesize-1].decode()
                begin=(pos+110+namesize+3)&~3; end=begin+size
                require(end<=len(buf),'truncated newc')
                pos=(end+3)&~3
                if name=='TRAILER!!!': break
                name=name.removeprefix('./')
                require(not name.startswith('/') and '..' not in name.split('/'),'unsafe newc path')
                files[name]={'mode':mode,'uid':fields[2],'gid':fields[3],'data':buf[begin:end]}
            if 'lib/apk/db/installed' in files: return files,start,pos
        except (ValueError,UnicodeDecodeError,SystemExit): pass
        start+=6

def packages(data):
    result={}
    for block in data.decode().split('\n\n'):
        values={line[:1]:line[2:] for line in block.splitlines() if len(line)>1 and line[1]==':' and line[:1] in ['P','V']}
        if 'P' in values: result[values['P']]=values['V']
    require(bool(result),'Missing installed package map')
    return result

p=argparse.ArgumentParser();p.add_argument('initramfs',type=pathlib.Path);p.add_argument('sysupgrade',type=pathlib.Path);p.add_argument('tools',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--expected-dtb',type=pathlib.Path,required=True);args=p.parse_args()
require(not args.output.exists(),'Refuse existing inspection output')
args.output.mkdir(mode=0o700,parents=True)
a=args.initramfs.read_bytes(); b=args.sysupgrade.read_bytes(); require(len(b)<30343168,'Firmware exceeds profile partition')
dtb=args.expected_dtb.read_bytes();lock=json.loads((pathlib.Path(__file__).parent/'input-lock.json').read_text())
require(digest(dtb)==lock['reference_dtb']['sha256'],'Reference DTB digest mismatch')
with tempfile.TemporaryDirectory(dir=args.output) as d:
    temp=pathlib.Path(d)
    snapshot=temp/'sysupgrade-snapshot.bin';snapshot.write_bytes(b);snapshot.chmod(0o400)
    decoded=unpack7z(a,temp,'initramfs',args.tools/'7zr')
    offset=b.find(b'hsqs');require(offset>=0,'Missing squashfs')
    permanent_kernel=unpack7z(vfs_kernel(b[:offset]),temp,'sysupgrade-kernel',args.tools/'7zr')
    require(decoded.endswith(dtb) and permanent_kernel.endswith(dtb),'Actual kernel DTB differs from exact verified hardware reference')
    ram,archive_offset,archive_bytes=cpio(decoded)
    offset=b.find(b'hsqs'); require(offset>=0,'Missing squashfs')
    root=temp/'root'
    subprocess.run([str(args.tools/'unsquashfs4'),'-processors','1','-no-xattrs','-excludes','-o',str(offset),'-d',str(root),str(snapshot),'dev'],stdout=subprocess.DEVNULL,check=True)
    disk={'.':{'mode':root.stat().st_mode,'data':b''}}
    for f in root.rglob('*'):
        s=f.lstat();name=str(f.relative_to(root))
        if stat.S_ISREG(s.st_mode):disk[name]={'mode':s.st_mode,'data':f.read_bytes()}
        elif stat.S_ISDIR(s.st_mode):disk[name]={'mode':s.st_mode,'data':b''}
        elif stat.S_ISLNK(s.st_mode):disk[name]={'mode':s.st_mode,'data':str(f.readlink()).encode()}
    metadata=args.output/'metadata.json'
    subprocess.run([str(args.tools/'fwtool'),'-i',str(metadata),str(snapshot)],check=True)
    require(snapshot.read_bytes()==b,'Native decoder changed the retained image snapshot')
    m=json.loads(metadata.read_text())
    require('hpe,1920-24g-poe-180w' in m.get('new_supported_devices',[]),'Wrong canonical sysupgrade hardware metadata')
    require(m.get('compat_version')=='1.1','Unexpected profile compatibility version')
    version=m.get('version',{})
    require(version.get('board')==lock['profile'] and version.get('target')==lock['target'] and version.get('version')==lock['openwrt_version'],'Wrong profile/target/release metadata')
    maps=[packages(x['lib/apk/db/installed']['data']) for x in [ram,disk]]
    require(maps[0]==maps[1],'Installed package maps differ')
    required=['ustp','realtek-poe','kmod-hwmon-gpiofan','dropbear','luci-base','uhttpd','uhttpd-mod-ubus','uhttpd-mod-ucode','openssh-sftp-server','ip-full','ip-bridge','tcpdump-mini']
    require(all(n in maps[0] for n in required),'Required package absent')
    require(not any(n in maps[0] for n in ['firewall4','dnsmasq','odhcpd','wpad-basic-mbedtls','ppp','owut']),'Excluded appliance service present')
    inventories=[]
    for tree in [ram,disk]:
        for name,item in tree.items():
            if not stat.S_ISREG(item['mode']):continue
            data=item['data']
            require(not private_key_payload(data),'Private PEM/OpenSSH key payload found')
            require(not ('dropbear_' in name and '_host_key' in name),'Embedded Dropbear host key')
        inventories.append({name:{'mode':oct(item['mode']&0o7777),'cpio_uid':item.get('uid'),'cpio_gid':item.get('gid'),'sha256':digest(item['data']),'bytes':len(item['data'])} for name,item in tree.items()})
    for n,x in zip(['initramfs','sysupgrade'],inventories):
        (args.output/(n+'-files.json')).write_text(json.dumps(x,indent=2)+'\n')
    report={'scope':'Offline structure/content checks only; no runtime, ASIC, PoE, thermal or recovery claim.','images':{args.initramfs.name:{'bytes':len(a),'sha256':digest(a)},args.sysupgrade.name:{'bytes':len(b),'sha256':digest(b)}},'package_count':len(maps[0]),'same_package_maps':True,'both_actual_kernels_match_verified_reference_DTB':True,'VFS_read_scope':'Read-only single openwrt-kernel.bin chain matching pinned mkh3cvfs geometry; not a general Comware VFS or stock-restoration tool.','reference_DTB_sha256':digest(dtb),'packages':maps[0],'required_packages_present':True,'excluded_services_absent':True,'no_supported_text_private_key_payloads_or_Dropbear_host_key_paths_found':True,'sysupgrade_below_partition_limit':True,'uncompressed_kernel_bytes':len(decoded),'permanent_uncompressed_kernel_bytes':len(permanent_kernel),'initramfs_archive_offset':archive_offset,'initramfs_archive_bytes':archive_bytes,'squashfs_offset':offset,'limits':'Squashfs /dev is excluded from unprivileged extraction; extracted host UID/GID are not image ownership (only native CPIO IDs are inventoried); no device nodes are created. Text payload scan covers plain/EC/RSA/DSA/OPENSSH/ENCRYPTED PRIVATE KEY markers; it does not cover arbitrary binary key formats, usign secrets or every possible secret. Combine with input mapping and filesystem review. Content inventories and private deployment outputs remain protected; runtime RAM headroom is not measured.'}
    (args.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('Offline image inspection complete; report written beside protected inputs.')
