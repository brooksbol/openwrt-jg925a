import os,pathlib,subprocess,hashlib,json
os.umask(0o077);p=pathlib.Path('/result');fixed=1700000000
mk=p/'epoch.mk';mk.write_text("all: export SOURCE_DATE_EPOCH=$(PKG_SOURCE_DATE_EPOCH)\nall:\n\t@python3 -c 'import os; print(os.environ[\"SOURCE_DATE_EPOCH\"])'\n")
def effective(pkg,override):
 args=['make','--no-print-directory','-s','-f',str(mk),'all','PKG_SOURCE_DATE_EPOCH='+str(pkg)]
 if override:args.append('SOURCE_DATE_EPOCH='+str(fixed))
 q=subprocess.run(args,env=dict(os.environ,SOURCE_DATE_EPOCH=str(fixed)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 if q.returncode:raise SystemExit('Make precedence fixture failed')
 return int(q.stdout.strip())
roots=[];raw=[];corrected=[]
for tag,t in [('a',1700000100),('b',1700000200)]:
 r=p/('root-'+tag);r.mkdir(mode=0o755);r.chmod(0o755);(r/'etc').mkdir(mode=0o755);(r/'etc').chmod(0o755);f=r/'etc/fixture';f.write_text('INF04 epoch fixture\n');f.chmod(0o644)
 for q in [r,*r.rglob('*')]:os.utime(q,(t,t),follow_symlinks=False)
 roots.append((r,t));raw.append(effective(t,False));corrected.append(effective(t,True))
def pack(r,epoch,name):
 f=p/name;args=['/tools/apk','mkpkg','--info','name:inf04-epoch-fixture','--info','version:1','--info','arch:noarch','--info','description:Offline epoch fixture','--info','license:MIT','--info','build-time:'+str(fixed),'--files',str(r),'--output',str(f)]
 q=subprocess.run(args,env=dict(os.environ,SOURCE_DATE_EPOCH=str(epoch)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(p/(name+'.log')).write_bytes(q.stdout)
 if q.returncode:raise SystemExit('APK epoch fixture failed')
 return f.read_bytes()
a=[pack(r,raw[i],'unfixed-'+str(i)+'.apk') for i,(r,t) in enumerate(roots)];b=[pack(r,corrected[i],'fixed-'+str(i)+'.apk') for i,(r,t) in enumerate(roots)]
if raw!=[1700000100,1700000200] or corrected!=[fixed,fixed] or a[0]==a[1] or b[0]!=b[1]:raise SystemExit('Epoch correction conditions failed')
if any(int((r/'etc/fixture').stat().st_mtime)!=t or (r/'etc/fixture').read_text()!='INF04 epoch fixture\n' for r,t in roots):raise SystemExit('Fixture input modified by packager')
result={'scope':'Author native GNU Make/APK synthetic timestamp proof; no installation or hardware','environment_pin_overridden_by_package_target':True,'Make_command_line_epoch_overrides_target_specific_export':True,'varying_effective_package_epochs_make_APKs_differ':True,'fixed_command_line_epoch_makes_APK_bytes_equal':True,'input_payload_and_file_mtimes_unchanged':True,'fixed_epoch':fixed,'fixed_APK_sha256':hashlib.sha256(b[0]).hexdigest(),'limits':'Synthetic packaging proof only; corrected actual pairs/repetition remain required.'}
(p/'report.json').write_text(json.dumps(result,indent=2)+'\n');print('Make target epoch replacement reproduced; command-line pin yields identical native APKs without modifying inputs.')
