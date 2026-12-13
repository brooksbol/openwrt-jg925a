#!/usr/bin/env python3
"""Reject stale/missing profile outputs; not image integrity or deployment proof."""
import argparse,pathlib,stat
p=argparse.ArgumentParser();p.add_argument('directory',type=pathlib.Path);p.add_argument('label');p.add_argument('--prune',action='store_true');a=p.parse_args()
def require(ok,message):
    if not ok:raise SystemExit(message)
patterns=['*hpe_1920-24g-poe-180w-initramfs-kernel.bin','*hpe_1920-24g-poe-180w-squashfs-sysupgrade.bin']
groups=[sorted(a.directory.glob(pattern)) for pattern in patterns]
for group in groups:
    for path in group:require(stat.S_ISREG(path.lstat().st_mode),'Unexpected nonregular candidate; stop')
if a.prune:
    for group in groups:
        for path in group:path.unlink()
    print('Prior generated candidates for the owned hardware profile removed.')
else:
    require(all(len(group)==1 for group in groups),'Missing or ambiguous image pair; make success is insufficient')
    for group in groups:
        path=group[0]
        require(a.label in path.name and path.stat().st_size>0,'Missing label or empty candidate')
    print('Both labelled candidate files exist; native content/integrity checks still required.')
