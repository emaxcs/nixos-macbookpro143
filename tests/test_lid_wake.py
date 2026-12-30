"""Simulate systemd calls against fake sysfs, never request sleep."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LidWake(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        script = (ROOT / 'scripts/lid-wake.sh').read_text()
        for prefix in ('/sys/', '/proc/', '/run/'):
            script = script.replace(prefix, str(self.root) + prefix)
        self.script = script.replace('$(uname -r)', '$KERNEL')
        (self.root / 'run').mkdir()
        self.model = self.put('sys/class/dmi/id/product_name', 'MacBookPro14,3')
        self.mode = self.put('sys/power/mem_sleep', 's2idle [deep]')
        self.spi = self.put('proc/acpi/wakeup', 'SPIT S3 *enabled')
        self.lid = self.put('proc/acpi/button/lid/LID0/state', 'state: open')
        self.wake = self.put('sys/bus/acpi/devices/PNP0C0D:00/physical_node/power/wakeup', 'enabled')
        self.marker = self.root / 'run/mbp143-lid-wake'

    def put(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def invoke(self, phase, cycle='a', kernel='6.18.70', action='suspend'):
        return subprocess.run(['bash', '-c', self.script, 'hook', phase, action],
                              env=dict(os.environ, KERNEL=kernel, INVOCATION_ID=cycle * 32),
                              capture_output=True).returncode

    def test_abort_or_resume_and_duplicate(self):
        self.assertEqual(self.invoke('pre'), 0)
        self.assertEqual(self.wake.read_text().strip(), 'disabled')
        self.assertNotEqual(self.invoke('pre'), 0)
        self.assertEqual(self.invoke('post', cycle='b'), 0)
        self.assertEqual(self.wake.read_text().strip(), 'disabled')
        self.lid.write_text('state: closed')
        self.assertEqual(self.invoke('post'), 0)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.wake.read_text().strip(), 'enabled')
        self.wake.write_text('disabled')
        self.assertEqual(self.invoke('post'), 0)
        self.assertEqual(self.wake.read_text(), 'disabled')

    def test_skip(self):
        for path, value in [(self.mode, '[s2idle] deep'), (self.lid, 'state: closed'),
                            (self.wake, 'disabled'), (self.spi, 'SPIT S3 *disabled'),
                            (self.model, 'MacBookPro14,2')]:
            old = path.read_text()
            path.write_text(value)
            before = self.wake.read_text()
            self.assertEqual(self.invoke('pre'), 0)
            self.assertFalse(self.marker.exists())
            self.assertEqual(self.wake.read_text(), before)
            path.write_text(old)
        self.assertEqual(self.invoke('pre', kernel='7.4.0'), 0)
        self.assertEqual(self.invoke('pre', action='hibernate'), 0)
        self.assertFalse(self.marker.exists())

    def test_failed_restore_keeps_marker(self):
        self.assertEqual(self.invoke('pre'), 0)
        self.wake.unlink()
        self.wake.mkdir()
        self.assertNotEqual(self.invoke('post'), 0)
        self.assertTrue(self.marker.exists())
        self.assertNotEqual(self.invoke('pre', cycle='b'), 0)
