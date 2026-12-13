import hashlib,json,os,pathlib,subprocess,sys
os.umask(0o077)
image,report,tools,index,out=map(pathlib.Path,sys.argv[1:6]);profile=sys.argv[6]
def require(ok,message):
 if not ok:raise SystemExit(message)
def sha(b):return hashlib.sha256(b).hexdigest()
require(profile in ['generic-staging','private-deployment'],'Wrong profile')
require(not out.exists(),'Refuse existing native-check output');out.mkdir(mode=0o700)
r=json.loads(report.read_text());data=image.read_bytes()
require(sha(data)==r['images'][image.name]['sha256'],'Image differs from inspected input')
snapshot=out/'image.bin';snapshot.write_bytes(data);snapshot.chmod(0o400)
def run(name,cmd):
 p=subprocess.run([str(x) for x in cmd],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (out/(name+'.log')).write_bytes(p.stdout);return p.returncode
root=out/'root'
require(run('extract',[tools/'unsquashfs4','-processors','1','-no-xattrs','-o',r['squashfs_offset'],'-d',root,snapshot,'bin','sbin','lib','usr/bin','usr/sbin','usr/lib','etc/config','etc/uci-defaults','etc/apk','etc/inf04-profile','etc/openwrt_release','etc/openwrt_version'])==0,'Native extraction failed')
require((root/'etc/inf04-profile').read_text().strip()==profile,'Extracted profile mismatch')
q=['qemu-mips','-L',root]
configs=[];absent=[]
for name in ['network','poe','dropbear','uhttpd']:
 if not (root/'etc/config'/name).exists():
  require(profile=='generic-staging' and name=='poe','Required configuration absent');absent.append(name);continue
 require(run('uci-'+name,[*q,root/'sbin/uci','-s','-c',root/'etc/config','export',name])==0,'Native UCI parsing failed: '+name);configs.append(name)
scripts=['etc/uci-defaults/99-inf04-staging']
if profile=='private-deployment':scripts.append('usr/sbin/inf04-enable-web')
for n,path in enumerate(scripts):
 require(run('shell-'+str(n),[*q,root/'bin/busybox','sh','-n',root/path])==0,'Native shell syntax failed')
idx=out/'packages.adb';idx.write_bytes(index.read_bytes());keys=root/'etc/apk/keys';apk=root/'usr/bin/apk'
require(run('target-apk-valid',[*q,apk,'--keys-dir',keys,'verify',idx])==0,'Target APK signature verification failed')
empty=out/'empty-keys';empty.mkdir()
missing=run('target-apk-missing-key',[*q,apk,'--keys-dir',empty,'verify',idx]);require(missing>0,'Target APK missing-key test failed or terminated by signal')
b=bytearray(idx.read_bytes());b[len(b)//2]^=1;bad=out/'corrupt.adb';bad.write_bytes(b)
corrupt=run('target-apk-corrupt',[*q,apk,'--keys-dir',keys,'verify',bad]);require(corrupt>0,'Target APK corruption test failed or terminated by signal')
require(run('native-owners',[tools/'unsquashfs4','-lln','-o',r['squashfs_offset'],snapshot])==0,'Native ownership listing failed')
require(snapshot.read_bytes()==data,'Native image snapshot changed')
result={'scope':'Author offline actual MIPS binaries under user-mode emulation; no kernel/device boot or service start.','profile':profile,'image_sha256':sha(data),'configs_parsed':configs,'generic_config_absent':absent,'shell_scripts_parsed':scripts,'target_APK_valid_with_image_key':True,'target_APK_missing_key_exit':missing,'target_APK_corrupt_index_exit':corrupt,'target_APK_sha256':sha(apk.read_bytes()),'target_UCI_sha256':sha((root/'sbin/uci').read_bytes()),'native_owner_listing_written':True,'limits':'Grammar/crypto tests only; option semantics, service startup, ASIC/PoE/thermal/recovery and runtime memory remain unverified. Ownership listing needs separate interpretation. Private extracted files/logs remain encrypted.'}
(out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
print('Native MIPS grammar and signature checks passed; owner listing retained.')
