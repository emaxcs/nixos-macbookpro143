import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


class T1Session(unittest.TestCase):
    def test_artwork(self):
        folder = Path('touchid/fr')
        labels = (folder/'labels.rs').read_text()
        entries = re.findall(r'width: (\d+), height: (\d+), pixels: include_bytes!\("([A-Za-z]+).gray"\)', labels)
        self.assertEqual(len(entries), 5)
        for width, height, name in entries:
            pixels = (folder/(name+'.gray')).read_bytes()
            self.assertEqual(len(pixels), int(width)*int(height))
            self.assertGreater(max(pixels), 200)
            self.assertLessEqual(int(width), 583)

    def test_relay_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, body in [('sleep', 'exit 0'), ('systemctl',
                    'echo x >>"$PATH/count"\n[ "$(wc -l <"$PATH/count")" -ge "$READY" ]')]:
                path = Path(tmp)/name
                path.write_text('#!' + shutil.which('bash') + '\n' + body + '\n')
                path.chmod(0o700)
            (Path(tmp)/'wc').symlink_to(shutil.which('wc'))
            count = Path(tmp)/'count'
            for ready, result in [(1, 0), (6, 0), (41, 1)]:
                count.write_text('')
                run = subprocess.run([shutil.which('bash'), 'touchid/wait-relay.sh'],
                                     env=dict(PATH=tmp, READY=str(ready)), capture_output=True)
                self.assertEqual(run.returncode, result)
                self.assertEqual(len(count.read_text().splitlines()), min(40, ready))
