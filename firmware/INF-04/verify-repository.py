#!/usr/bin/env python3
"""Offline native APK index/signature/dependency checks; never installs packages."""
import argparse, hashlib, json, pathlib, re, subprocess

p=argparse.ArgumentParser()
for name in ['apk','index','public_key','image_report','output']:
    p.add_argument(name,type=pathlib.Path)
a=p.parse_args()
a.output=a.output.absolute()
def require(ok,message):
    if not ok:raise SystemExit(message)
def sha(b):return hashlib.sha256(b).hexdigest()
require(not a.output.exists(),'Refuse existing repository-check output')
a.output.mkdir(parents=True,mode=0o700)
repo=a.output/'repository';repo.mkdir()
key=a.public_key.read_bytes()
require(len(key)<16384 and key.strip().startswith(b'-----BEGIN PUBLIC KEY-----') and key.strip().endswith(b'-----END PUBLIC KEY-----'),'Expected public-key PEM only')
keys=a.output/'keys';keys.mkdir();(keys/'public-key.pem').write_bytes(key)
empty=a.output/'empty-keys';empty.mkdir()
root=a.output/'apk-root';root.mkdir()
fetched=a.output/'fetched';fetched.mkdir()
original=a.index.read_bytes();snapshot=repo/'packages.adb';snapshot.write_bytes(original)
# Input workspace must be quiescent/read-only. Native fetch authenticates archive
# contents against this retained signed index, even if an archive changes.
for f in a.index.parent.glob('*.apk'):
    (repo/f.name).symlink_to(f.resolve())
def run(name,args):
    r=subprocess.run([str(a.apk),*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (a.output/(name+'.log')).write_bytes(r.stdout)
    return r.returncode
valid=run('valid',['--keys-dir',str(keys),'verify',str(snapshot)])
require(valid==0,'Native signed-index verification failed; inspect protected log')
untrusted=run('missing-key',['--keys-dir',str(empty),'verify',str(snapshot)])
require(untrusted>0,'Native verification accepted index without trusted key')
corrupt=bytearray(original);require(len(corrupt)>64,'Index is unexpectedly short')
corrupt[len(corrupt)//2]^=1;bad=a.output/'corrupt.adb';bad.write_bytes(corrupt)
corrupted=run('corrupt',['--keys-dir',str(keys),'verify',str(bad)])
require(corrupted>0,'Native verification accepted corrupted index')
packages=json.loads(a.image_report.read_text())['packages']
require(0<len(packages)<=512,'Unexpected installed package count')
require(all(re.fullmatch(r'[a-z0-9][a-z0-9+_.-]*',n) and isinstance(v,str) and re.fullmatch(r'[A-Za-z0-9+_.~:-]+',v) for n,v in packages.items()),'Invalid package name/version')
code=run('fetch',['--root',str(root),'--arch','mips_24kc','--keys-dir',str(keys),
    '--repositories-file','/dev/null','--repository',snapshot.as_uri(),'--no-network','--no-cache',
    'fetch','--recursive','--output',str(fetched),*[n+'='+v for n,v in sorted(packages.items())]])
require(code==0,'Native offline dependency/archive verification failed; inspect protected log')
# Challenge a package body through the same authenticated index in a separate
# disposable repository; never change an input archive or the successful copy.
sample=sorted(packages)[0];filename=sample+'-'+packages[sample]+'.apk'
require((fetched/filename).is_file(),'Cannot locate authenticated sample archive')
badrepo=a.output/'bad-repository';badrepo.mkdir()
(badrepo/'packages.adb').write_bytes(original)
for f in a.index.parent.glob('*.apk'):
    (badrepo/f.name).symlink_to(f.resolve())
control=a.output/'sample-control';control.mkdir()
control_code=run('sample-control',['--root',str(root),'--arch','mips_24kc','--keys-dir',str(keys),
    '--repositories-file','/dev/null','--repository',(badrepo/'packages.adb').as_uri(),
    '--no-network','--no-cache','fetch','--recursive','--output',str(control),sample+'='+packages[sample]])
require(control_code==0,'Matched healthy archive fetch failed; corruption case is inconclusive')
(badrepo/filename).unlink()
payload=bytearray((fetched/filename).read_bytes())
require(len(payload)>64,'Sample archive unexpectedly short')
payload[len(payload)//2]^=1;(badrepo/filename).write_bytes(payload)
badout=a.output/'bad-fetch';badout.mkdir()
archive_code=run('corrupt-archive',['--root',str(root),'--arch','mips_24kc','--keys-dir',str(keys),
    '--repositories-file','/dev/null','--repository',(badrepo/'packages.adb').as_uri(),
    '--no-network','--no-cache','fetch','--recursive','--output',str(badout),sample+'='+packages[sample]])
require(archive_code>0,'Native fetch accepted corrupted archive; do not qualify integrity')
require(a.index.read_bytes()==original,'Input index changed during verification')
files={f.name:sha(f.read_bytes()) for f in sorted(fetched.glob('*.apk'))}
require(len(files)>=len(packages),'Fewer fetched archives than installed packages')
report={'scope':'Author offline native APK verification/fetch only; no installation or device operation.',
    'index_sha256':sha(original),'native_apk_sha256':sha(a.apk.read_bytes()),
    'signed_index_valid':True,'missing_trusted_key_rejected':True,'corrupted_index_rejected':True,
    'matched_healthy_archive_fetch_passed':True,'corrupted_archive_rejected':True,'rejection_exit_codes':{'missing_key':untrusted,'corrupt_index':corrupted,'corrupt_archive':archive_code},'native_recursive_offline_fetch_passed':True,'installed_package_count':len(packages),
    'fetched_archive_count':len(files),'fetched_archives':files,
    'limits':'No individual APK signature claim; native fetch authenticates archives/dependencies through the signed repository index. Input workspace must be quiescent. Private reports/logs/packages stay encrypted.'}
(a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('Offline repository signature, rejection and dependency checks passed.')
