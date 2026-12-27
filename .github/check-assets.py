"""Validate release payloads without printing any captured identifiers."""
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
    required = {'wifi-rescue.sh', 'prepare-nvram.sh', 'README.txt', 'INSTALLATION.fr.md',
                'INSTALLATION.en.md', 'SHA256SUMS', 'firmware/brcmfmac43602-pcie.bin'}
    names = archive.namelist()
    notices = [x for x in names if x.startswith('firmware/') and 'bcm43xx' in x.lower()]
    if len(notices) != 1 or len(names) != len(required)+1 or set(names) != required.union(notices):
        sys.exit('Unexpected Wi-Fi payload')
    for name in names:
        if not name.endswith('.bin') and list(audit.problems(Path(name), archive.read(name))):
            sys.exit('Unexpected private content in Wi-Fi kit')
if (root/'prepare-macos.sh').read_bytes() != Path('offline/prepare-macos.sh').read_bytes():
    sys.exit('macOS script mismatch')
print('Source archive and USB kit verified')
