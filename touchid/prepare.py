#!/usr/bin/env python3
"""Verify pinned upstream sources before patching. Extract only into a new private workspace."""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
import subprocess
import tarfile
import urllib.request

HERE = Path(__file__).resolve().parent


def tree_digest(root):
    """Hash relative names, executable flags and file contents, ignoring tar metadata."""
    digest = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError('unexpected source entry')
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode() + b'\0')
            digest.update(bytes([bool(path.stat().st_mode & 0o100)]))
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def check_tree(root, pin):
    if tree_digest(root) != pin['treeSha256']:
        raise ValueError('source tree checksum mismatch')


def prepare(cache, work, fetch):
    pins = json.loads((HERE / 'sources.json').read_text())
    work.mkdir(mode=0o700)
    for name, pin in pins.items():
        revision = pin['rev']
        archive = cache / (name + '.tar.gz')
        if 'treeSha256' in pin and (cache/name).is_dir():
            shutil.copytree(cache/name, work/name, symlinks=True)
            check_tree(work/name, pin)
            for path in [work/name, *(work/name).rglob('*')]:
                path.chmod(path.stat().st_mode | 0o200)
            continue
        if fetch and not archive.exists():
            cache.mkdir(exist_ok=True)
            url = (f'https://codeload.github.com/standardagents/t1bridge/tar.gz/{revision}'
                   if name == 't1bridge' else
                   f'https://gitlab.freedesktop.org/libfprint/{name}/-/archive/'
                   f'{revision}/{name}-{revision}.tar.gz')
            with urllib.request.urlopen(url, timeout=60) as response:
                blob = response.read()
        else:
            blob = archive.read_bytes()
        if 'treeSha256' not in pin and hashlib.sha256(blob).hexdigest() != pin['sha256']:
            raise ValueError(f'{name} checksum mismatch')
        import io
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            root = Path(tmp) / f'{name}-{revision}'
            with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tar:
                for member in tar:
                    if 'treeSha256' in pin and not (member.isfile() or member.isdir()):
                        raise ValueError('unexpected source entry')
                    tar.extract(member, tmp, filter='data')
            if 'treeSha256' in pin:
                check_tree(root, pin)
            root.rename(work / name)
        if not archive.exists():
            with archive.open('xb') as output:
                output.write(blob)
    bridge = work / 't1bridge'
    if (bridge/'Cargo.lock').read_bytes() != (HERE/'Cargo.lock').read_bytes():
        raise ValueError('unexpected Cargo.lock')
    for name in pins:
        patches = ([HERE/'usb-lab.patch'] if name == 't1bridge' else
                   sorted((bridge/'packaging/arch'/f'{name}-t1bridge').glob('*.patch')))
        if len(patches) != (1 if name == 't1bridge' else 2):
            raise ValueError('unexpected patch set')
        for patch in patches:
            subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', '-p1',
                            '-i', str(patch.resolve())], cwd=work/name, check=True)
    subprocess.run(['bash', HERE/'offline-import.sh', bridge, HERE/'import-backup.rs'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache', type=Path)
    parser.add_argument('work', type=Path)
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    prepare(args.cache.resolve(), args.work.resolve(), args.fetch)
