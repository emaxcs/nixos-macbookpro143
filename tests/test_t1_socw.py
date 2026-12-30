"""Exercise the actual shell logic against a private fake firmware interface."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Socw(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        script = (ROOT / 'scripts/t1-socw-sleep-hook.sh').read_text()
        # No production path override, even through the environment.
        for prefix in ('/sys/', '/proc/', '/run/'):
            script = script.replace(prefix, str(self.root) + prefix)
        self.script = script.replace('$(uname -r)', '$KERNEL')
        self.put('sys/class/dmi/id/product_name', 'MacBookPro14,3')
        self.put('sys/power/mem_sleep', 's2idle [deep]')
        self.put('sys/module/apple_ibridge/parameters/skip_acpi_power', '1')
        self.put('sys/bus/acpi/devices/APP7777:00/path', r'\_SB_.PCI0.XHC1.RHUB.ASOC')
        self.put('proc/acpi/call', '')
        (self.root / 'run').mkdir()
        self.call = self.root / 'proc/acpi/call'

    def put(self, path, value):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(value)

    def invoke(self, phase, action='suspend', result='0x0', cycle='a', kernel='6.18.70', stack='hid', guard=1):
        stub = 'tr() { printf "%s" "$REPLY"; }\n'
        return subprocess.run(['bash', '-c', stub + self.script.replace('guard-t1-ncm t1ncm0', f'(exit {guard})'), 'hook', phase, action, stack],
                              env=dict(os.environ, KERNEL=kernel, REPLY=result,
                                       INVOCATION_ID=cycle * 32), capture_output=True).returncode

    def test_pair_and_duplicates(self):
        self.assertEqual(self.invoke('post'), 0)
        self.assertEqual(self.call.read_text(), '')
        self.assertEqual(self.invoke('pre'), 0)
        self.assertEqual(self.call.read_text(), '\\_SB_.PCI0.XHC1.RHUB.ASOC.SOCW 0x0\n')
        self.assertNotEqual(self.invoke('pre'), 0)
        self.assertEqual(self.invoke('post', cycle='b'), 0)
        self.assertTrue(self.call.read_text().endswith('0x0\n'))
        self.assertEqual(self.invoke('post'), 0)
        self.assertTrue(self.call.read_text().endswith('0x1\n'))
        self.call.write_text('')
        self.assertEqual(self.invoke('post'), 0)
        self.assertEqual(self.call.read_text(), '')

    def test_gates(self):
        self.assertEqual(self.invoke('pre', 'hibernate'), 0)
        self.assertNotEqual(self.invoke('pre', kernel='7.4.0'), 0)
        self.put('sys/power/mem_sleep', '[s2idle] deep')
        self.assertNotEqual(self.invoke('pre'), 0)
        self.put('sys/power/mem_sleep', '[deep]')
        self.put('sys/module/apple_ibridge/parameters/skip_acpi_power', '0')
        self.assertNotEqual(self.invoke('pre'), 0)
        self.put('sys/class/dmi/id/product_name', 'other')
        self.assertEqual(self.invoke('pre'), 0)
        self.assertEqual(self.call.read_text(), '')

    def test_failure(self):
        self.assertNotEqual(self.invoke('pre', result='Error'), 0)
        self.assertEqual(self.invoke('post'), 0)
        self.assertTrue(self.call.read_text().endswith('0x0\n'))
        self.assertEqual(self.invoke('pre'), 0)
        self.assertNotEqual(self.invoke('post', result='Error'), 0)
        self.assertNotEqual(self.invoke('pre', cycle='b'), 0)

    def test_t1bridge_pair(self):
        for module in ('appletbdrm', 't1_cfgsel'):
            (self.root / 'sys/module' / module).mkdir()
        self.assertNotEqual(self.invoke('pre', stack='t1bridge', guard=0), 0)
        (self.root / 'sys/module/apple_ibridge').rename(self.root / 'legacy')
        self.assertNotEqual(self.invoke('pre', stack='t1bridge'), 0)
        self.assertNotEqual(self.invoke('pre', stack='t1bridge', guard=0, kernel='6.18.71'), 0)
        self.assertEqual(self.call.read_text(), '')
        self.assertEqual(self.invoke('pre', stack='t1bridge', guard=0), 0)
        self.assertTrue(self.call.read_text().endswith('0x0\n'))
        self.assertEqual(self.invoke('post', stack='t1bridge'), 0)
        self.assertTrue(self.call.read_text().endswith('0x1\n'))
