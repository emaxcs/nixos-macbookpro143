"""Validate release payloads without printing any captured identifiers."""
import hashlib
import importlib.util
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

root = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('audit', Path(__file__).with_name('check-public-tree.py'))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
expected = set(subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')[:-1])
with tarfile.open(root/'mbp143-sources.tar.gz') as archive:
    seen = set()
    for item in archive:
        if item.isdir():
            continue
        path = item.name.removeprefix('mbp143/')
        if not item.isfile() or path not in expected or path in seen:
            sys.exit('Unexpected source archive entry')
        if archive.extractfile(item).read() != Path(path).read_bytes():
            sys.exit('Source content mismatch')
        seen.add(path)
    if seen != expected:
        sys.exit('Missing source file')
with zipfile.ZipFile(root/'mbp143-offline-wifi.zip') as archive:
    required = {'LICENSE', 'wifi-rescue.sh', 'prepare-nvram.sh', 'README.txt', 'INSTALLATION.fr.md',
                'INSTALLATION.en.md', 'SHA256SUMS', 'firmware/brcmfmac43602-pcie.bin'}
    names = archive.namelist()
    notices = [x for x in names if x.startswith('firmware/') and 'bcm43xx' in x.lower()]
    if len(notices) != 1 or len(names) != len(required)+1 or set(names) != required.union(notices):
        sys.exit('Unexpected Wi-Fi payload')
    if archive.read('LICENSE') != Path('LICENSE').read_bytes():
        sys.exit('Missing MIT notice')
    pinned = {
        'firmware/brcmfmac43602-pcie.bin': 'bf4cfc23ee952a3d82ef33a0f5f87853201c98f1bed034876a910f354f37862d',
        notices[0]: 'b16056fc91b82a0e3e8de8f86c2dac98201aa9dc3cbd33e8d38f1b087fcec30d',
    }
    for path, digest in pinned.items():
        if hashlib.sha256(archive.read(path)).hexdigest() != digest:
            sys.exit('Review changed firmware or redistribution terms')
    for name in names:
        if not name.endswith('.bin') and list(audit.problems(Path(name), archive.read(name))):
            sys.exit('Unexpected private content in Wi-Fi kit')
if (root/'prepare-macos.sh').read_bytes() != Path('offline/prepare-macos.sh').read_bytes():
    sys.exit('macOS script mismatch')
notice = '\n'.join(('# '+line).rstrip() for line in Path('LICENSE').read_text().splitlines())
if notice not in (root/'prepare-macos.sh').read_text():
    sys.exit('Standalone script missing MIT notice')
print('Source archive and USB kit verified')
