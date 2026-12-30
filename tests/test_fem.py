"""Check the upstream hunk and fail closed on ambiguous backports."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / 'packages/linux-dab5da625c6c.patch'


class AppleFEM(unittest.TestCase):
    def test_upstream_and_backport(self):
        self.assertEqual(hashlib.sha256(PATCH.read_bytes()).hexdigest(),
                         'ed71a840ac4abe7fe08b8a6fcf3007e4f0e49228b25a7b4ccac2447d612e2afb')
        # Reconstruct the context of this insertion-only Linux hunk.
        lines = PATCH.read_text().splitlines(keepends=True)
        context = ''.join(line[1:] for line in lines if line.startswith(' '))
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'pcie.c'
            src.write_text(context)
            def run():
                return subprocess.run(['bash', ROOT/'portable/fem.sh', ROOT/'packages'],
                                      cwd=tmp, capture_output=True, text=True)
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            patched = src.read_text()
            self.assertEqual(patched.count('brcmf_pcie_43602_apple_femctrl(devinfo);'), 1)
            self.assertEqual(run().returncode, 0)
            self.assertEqual(src.read_text(), patched)
            for changed in (patched.replace('0x0157', '0x0000'),
                            patched.replace('brcmf_pcie_43602_apple_femctrl(devinfo);', ''),
                            context.replace('BRCM_CC_43602_CHIP_ID', 'UNKNOWN_CHIP')):
                src.write_text(changed)
                self.assertNotEqual(run().returncode, 0)
                self.assertEqual(src.read_text(), changed)
