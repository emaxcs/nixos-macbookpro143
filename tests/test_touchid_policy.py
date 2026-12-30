# SPDX-License-Identifier: GPL-2.0-or-later
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from touchid.manager.policy import state


class PamPolicy(unittest.TestCase):
    def test_direct_and_indirect(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(state("sudo", root), "missing")
            for rule, expected in [
                ("auth sufficient /lib/security/pam_fprintd.so", "direct"),
                ("auth [success=done default=ignore] pam_fprintd.so", "direct"),
                ("# auth sufficient pam_fprintd.so", "absent"),
                ("auth required pam_unix.so # pam_fprintd.so", "absent"),
                ("account required pam_fprintd.so", "absent"),
                ("auth include common-auth", "unknown"),
                ("@include common-auth", "unknown"),
                ("auth substack system-auth", "unknown"),
            ]:
                (root / "sudo").write_text(rule)
                self.assertEqual(state("sudo", root), expected, rule)
