#!/usr/bin/env python3
"""Verify the same archives as Nix. Extract only into a new private workspace."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import urllib.request

HERE = Path(__file__).resolve().parent


def prepare(cache, work, fetch):
    pins = json.loads((HERE / 'sources.json').read_text())
    work.mkdir(mode=0o700)
    for name, pin in pins.items():
        revision = pin['rev']
        archive = cache / (name + '.tar.gz')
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
        if hashlib.sha256(blob).hexdigest() != pin['sha256']:
            raise ValueError(f'{name} checksum mismatch')
        if not archive.exists():
            with archive.open('xb') as output:
                output.write(blob)
        import io
        with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as tar:
            tar.extractall(work, filter='data')
        (work / f'{name}-{revision}').rename(work / name)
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
