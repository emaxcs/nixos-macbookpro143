import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1]/'offline/prepare-macos.sh'


class MacKit(unittest.TestCase):
    def test_refuse_checksum_and_existing_destination(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name, body in {'uname': 'echo Darwin', 'sysctl': 'echo MacBookPro14,3',
                               'curl': 'echo bad > "${!#}"', 'shasum': 'exit 1',
                               'unzip': 'touch extracted'}.items():
                f = root/name
                f.write_text('#!/usr/bin/env bash\n' + body + '\n')
                f.chmod(0o755)
            for existing in (False, True):
                if existing:
                    (root/'mbp143').mkdir()
                proc = subprocess.run(['bash', str(SCRIPT)], cwd=root, capture_output=True,
                                      env=dict(os.environ, PATH=work+':'+os.environ['PATH']))
                self.assertNotEqual(proc.returncode, 0)
                self.assertFalse((root/'extracted').exists())
                self.assertEqual((root/'mbp143').exists(), existing)
