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
    required = {'LICENSE', 'wifi-rescue.sh', 'prepare-nvram.sh', 'README.txt', 'INSTALLATION.fr.md',
                'INSTALLATION.en.md', 'SHA256SUMS'}
    names = archive.namelist()
    if len(names) != len(required) or set(names) != required:
        sys.exit('Only text files allowed in rescue kit')
    if archive.read('LICENSE') != Path('LICENSE').read_bytes():
        sys.exit('Missing MIT notice')
    for name in names:
        archive.read(name).decode('utf-8')
        if list(audit.problems(Path(name), archive.read(name))):
            sys.exit('Unexpected private content in Wi-Fi kit')
if (root/'prepare-macos.sh').read_bytes() != Path('offline/prepare-macos.sh').read_bytes():
    sys.exit('macOS script mismatch')
notice = '\n'.join(('# '+line).rstrip() for line in Path('LICENSE').read_text().splitlines())
if notice not in (root/'prepare-macos.sh').read_text():
    sys.exit('Standalone script missing MIT notice')
print('Source archive and USB kit verified')
