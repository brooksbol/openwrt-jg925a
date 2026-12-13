#!/usr/bin/env python3
"""Export a frozen public recipe, preserving Git bytes and executable modes."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess


def export(repo, revision, destination):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])
    commit = git('rev-parse', '--verify', revision + '^{commit}').decode().strip()
    rows = git('ls-tree', '-rz', commit, 'firmware/INF-04').split(b'\0')
    files = []
    for row in filter(None, rows):
        header, name = row.split(b'\t', 1)
        mode, kind, oid = header.decode().split()
        relative = PurePosixPath(name.decode()).relative_to('firmware/INF-04')
        if kind != 'blob' or mode not in ('100644', '100755') or '..' in relative.parts:
            raise ValueError('Unsupported recipe tree entry')
        files.append((relative, mode, git('cat-file', 'blob', oid)))
    if not files:
        raise ValueError('No recipe files at revision')
    # Refuse replacement, including a dangling symlink. No cleanup deletes evidence.
    destination.mkdir(mode=0o755)
    destination.chmod(0o755)
    manifest = {}
    for relative, mode, data in files:
        target = destination / str(relative)
        missing = []
        parent = target.parent
        while parent != destination:
            missing.append(parent)
            parent = parent.parent
        for parent in reversed(missing):
            parent.mkdir(mode=0o755, exist_ok=True)
            parent.chmod(0o755)
        with target.open('xb') as stream:
            stream.write(data)
        target.chmod(0o755 if mode == '100755' else 0o644)
        if target.read_bytes() != data:
            raise ValueError('Export readback mismatch')
        manifest[str(relative)] = {'sha256': hashlib.sha256(data).hexdigest(),
                                   'mode': oct(target.stat().st_mode & 0o777)}
    return {'commit': commit, 'file_count': len(files), 'files': manifest,
            'scope': 'Public recipe only; private deployment configuration excluded'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('revision')
    parser.add_argument('new_destination', type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.repository, args.revision, args.new_destination), indent=2))
