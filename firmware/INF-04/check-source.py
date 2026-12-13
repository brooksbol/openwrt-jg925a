#!/usr/bin/env python3
"""Verify the pinned core and exact metadata-only recipe adjustment."""
import hashlib,json,pathlib,subprocess,sys

def require(ok, message):
    if not ok: raise SystemExit(message)
def git(*args):return subprocess.check_output(['git','-c','core.filemode=true','--no-optional-locks',*args])
recipe=pathlib.Path(__file__).resolve().parent
lock=json.loads((recipe/'input-lock.json').read_text()); adjustment=lock['image_packaging_adjustment'];path=adjustment['file']
require(git('rev-parse','HEAD').decode().strip()==lock['core_commit'],'Core revision mismatch')
require(subprocess.run(['git','diff','--cached','--quiet']).returncode==0,'Staged core drift')
require(not git('diff','--summary','HEAD'),'Tracked source mode/type drift')
status=git('status','--porcelain','-z','--untracked-files=no')
require(status in [b'',(' M '+path+'\0').encode()],'Unrelated tracked core drift')
original=git('show','HEAD:'+path)
require(hashlib.sha256(original).hexdigest()==adjustment['original_sha256'],'Unexpected original image recipe')
patch=recipe/'reproducible-7z.patch'
require(hashlib.sha256(patch.read_bytes()).hexdigest()==adjustment['patch_sha256'],'Image-recipe patch digest mismatch')
current=pathlib.Path(path).read_bytes();current_hash=hashlib.sha256(current).hexdigest()
if '--apply' in sys.argv and current_hash==adjustment['original_sha256']:
    require(status==b'','Original source status mismatch')
    subprocess.run(['git','apply','--check',str(patch)],check=True)
    subprocess.run(['git','apply',str(patch)],check=True)
current=pathlib.Path(path).read_bytes()
require(hashlib.sha256(current).hexdigest()==adjustment['adjusted_sha256'],'Unexpected image-recipe content')
require(git('status','--porcelain','-z','--untracked-files=no')==(' M '+path+'\0').encode(),'Post-check tracked source drift')
require(subprocess.run(['git','diff','--cached','--quiet']).returncode==0,'Post-check staged source drift')
require(not git('diff','--summary','HEAD'),'Post-check source mode/type drift')
print('Core pin and exact one-line image timestamp adjustment verified.')
