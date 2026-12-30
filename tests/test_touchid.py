"""USB descriptor parsing, privacy and lab packaging only. No simulated biometrics."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from touchid import probe, prepare


class TouchID(unittest.TestCase):
    def test_bad_descriptor(self):
        for raw in [b'\0\2', b'\1', b'\2\4', b'\x08\x02', b'\x03\x05\0']:
            with self.assertRaises(ValueError):
                probe.configurations(raw)

    def test_usb_contract(self):
        data = bytearray()
        for i, alt, cls, bulk in [
                (0, 0, '000000', []), (1, 0, '000000', []), (2, 0, '000000', []),
                (3, 0, '100000', [0x85, 2]), (4, 0, '020d00', []),
                (5, 1, '0a0001', [0x86, 4]), (6, 0, '000000', []),
                (7, 0, 'fff911', [0x88, 5])]:
            data.extend([9, 4, i, alt, len(bulk), *bytes.fromhex(cls), 0])
            for endpoint in bulk:
                data.extend([7, 5, endpoint, 2, 64, 0, 0])
        raw = bytes([9, 2, len(data)+9, 0, 8, 2, 0, 128, 0]) + data
        self.assertEqual(probe.candidates(raw), [2])
        self.assertEqual(probe.candidates(raw[:-7]), [])
        with self.assertRaises(ValueError):
            probe.configurations(raw + raw)

    def test_no_efi_access(self):
        with patch.object(Path, 'read_text', side_effect=PermissionError):
            self.assertEqual(probe.efi_status(), 'unknown')

    def test_offline_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'t1bridge.tar.gz').write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                prepare.prepare(root, root/'work', False)

    def test_no_alternate_ncm(self):
        self.assertNotEqual(subprocess.run(['sh', 'touchid/guard-t1-ncm', 'lo']).returncode, 0)

    def test_pin_format(self):
        pins = json.loads((prepare.HERE/'sources.json').read_text())
        self.assertEqual(set(pins), {'libfprint', 'fprintd', 't1bridge'})
        for name, pin in pins.items():
            self.assertRegex(pin['rev'], '^[a-f0-9]{40}$')
            self.assertRegex(pin['sha256'], '^[a-f0-9]{64}$')
            if name != 't1bridge':
                self.assertRegex(pin['treeSha256'], '^[a-f0-9]{64}$')
                self.assertRegex(pin['narHash'], '^sha256-[a-zA-Z0-9+/]{43}=$')

    def test_source_tree_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / 'source.c'
            file.write_bytes(b'original')
            pin = {'treeSha256': prepare.tree_digest(root)}
            file.touch()
            prepare.check_tree(root, pin)
            file.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                prepare.check_tree(root, pin)
            file.write_bytes(b'original')
            file.chmod(0o755)
            with self.assertRaises(ValueError):
                prepare.check_tree(root, pin)
            file.chmod(0o644)
            file.rename(root / 'other.c')
            with self.assertRaises(ValueError):
                prepare.check_tree(root, pin)
            file.symlink_to('other.c')
            with self.assertRaises(ValueError):
                prepare.check_tree(root, pin)
