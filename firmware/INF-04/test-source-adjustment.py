#!/usr/bin/env python3
"""Exercise the recipe adjustment on a disposable clone, never the input tree."""
import hashlib,json,pathlib,shutil,subprocess,sys,tempfile
recipe=pathlib.Path(__file__).resolve().parent;source=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='inf04-source-guard-',dir=source.parent) as directory:
    root=pathlib.Path(directory);tree=root/'source';copy=root/'recipe';copy.mkdir()
    for name in ['check-source.py','input-lock.json','reproducible-7z.patch']:shutil.copyfile(recipe/name,copy/name)
    subprocess.run(['git','clone','--shared','--quiet',str(source),str(tree)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def check(*args):return subprocess.run(['python3',str(copy/'check-source.py'),*args],cwd=tree,capture_output=True).returncode
    def git(*args):subprocess.run(['git',*args],cwd=tree,check=True,capture_output=True)
    assert check('--apply')==0 and check()==0
    target=tree/'target/linux/realtek/image/Makefile';adjusted=target.read_bytes()
    git('config','core.filemode','false')
    mode=target.stat().st_mode;target.chmod(mode|0o111);assert check()!=0;target.chmod(mode)
    git('add',str(target));assert check()!=0;git('reset','--quiet','HEAD',str(target))
    other=tree/'rules.mk';original=other.read_bytes();other.write_bytes(original+b'\n# fixture\n');assert check()!=0;other.write_bytes(original)
    target.write_bytes(adjusted+b'\n# fixture\n');assert check()!=0;target.write_bytes(adjusted)
    patch=copy/'reproducible-7z.patch';original_patch=patch.read_bytes();patch.write_bytes(original_patch+b'\n');assert check()!=0;patch.write_bytes(original_patch)
    git('-c','user.name=fixture','-c','user.email=fixture@example.invalid','commit','--allow-empty','-qm','wrong revision fixture');assert check()!=0
    result={'scope':'Actual pinned core in a temporary shared clone; original and running build untouched.','exact_patch_apply_and_verify':True,'staged_core_drift_denied':True,'unrelated_tracked_drift_denied':True,'extra_target_edit_denied':True,'altered_patch_bytes_denied':True,'wrong_core_revision_denied':True,'tracked_executable_mode_drift_denied':True,'core_filemode_false_cannot_bypass_mode_check':True,'checker_sha256':hashlib.sha256((recipe/'check-source.py').read_bytes()).hexdigest(),'patch_sha256':hashlib.sha256((recipe/'reproducible-7z.patch').read_bytes()).hexdigest()}
    (recipe/'validation-source-adjustment.json').write_text(json.dumps(result,indent=2)+'\n')
print('Exact-source adjustment negative checks PASS; no input tree modified.')
