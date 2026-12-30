"""Exercise the renderer protocol without access to a real sink or desktop."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Desktop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for command in ('timeout', 'awk', 'grep'):
            (self.root / command).symlink_to(shutil.which(command))
        self.bash = shutil.which('bash')
        self.stub('wpctl', 'echo "Volume: 0.58 [MUTED]"')
        self.stub('gdbus', 'exit 1')

    def stub(self, name, body):
        path = self.root / name
        path.write_text(f'#!{self.bash}\n{body}\n')
        path.chmod(0o700)

    def call(self, *args):
        return subprocess.run([self.bash, 'touchid/gnome/provider', 'v1', *args],
                              env={'PATH': str(self.root), 'T1BRIDGE_GNOME_SYSFS': str(self.root)},
                              text=True, capture_output=True, timeout=2)

    def test_audio_and_feedback_only(self):
        self.assertEqual(self.call('status').stdout, 'T1BRIDGE-DESKTOP 1 9 58 1\n')

    def test_no_sink(self):
        self.stub('wpctl', 'exit 1')
        self.assertEqual(self.call('status').stdout, 'T1BRIDGE-DESKTOP 1 8 - -\n')

    def test_no_amplification(self):
        for value in ('101', '-1', '1.1', 'invalid'):
            self.assertEqual(self.call('set-volume', value).returncode, 2)

    def test_volume_command(self):
        self.stub('wpctl', 'echo "$*" >>"$PATH/commands"')
        self.assertEqual(self.call('set-volume', '35').returncode, 0)
        self.assertEqual((self.root / 'commands').read_text().splitlines()[0],
                         'set-volume @DEFAULT_AUDIO_SINK@ 35%')
