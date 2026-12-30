import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('public', Path(__file__).resolve().parents[1]
                                              / '.github/check-public-tree.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class Publication(unittest.TestCase):
    def test_synthetic_private_patterns(self):
        for sample in [b'Live' + b'box-' + b'ABCD', b'ssid' + b'=example',
                       b':'.join([b'ab'] * 6), b'serial' + b'=TEST01234',
                       b'/ho' + b'me/user/file', b'ghp_' + b'X' * 40, b'machine-id=' + b'a' * 32]:
            self.assertTrue(list(audit.problems(Path('docs/report.md'), sample)))

    def test_host_files(self):
        for path in ['private/output', 'wifi.nvram', 'configuration.nix', 'backup.key',
                     'capture.log', 'wifi-nvram.txt', 'machine.memboot']:
            self.assertTrue(list(audit.problems(Path(path), b'')))
        self.assertFalse(list(audit.problems(Path('examples/configuration.nix'), b'')))
