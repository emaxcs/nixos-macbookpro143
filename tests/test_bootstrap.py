"""Run prepare against a synthetic host, with no root, Nix or firmware access."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Bootstrap(unittest.TestCase):
    def test_prepare_pinned_and_refuse_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = root / 'etc/nixos'
            cfg.mkdir(parents=True)
            for path in (ROOT / 'tests/fixtures/official-install').glob('*.nix'):
                (cfg / path.name).write_bytes(path.read_bytes())
            source = root / 'project'
            source.mkdir()
            (source / 'flake.lock').write_text('{}')
            script = (ROOT / 'scripts/bootstrap.sh').read_text()
            script = script.replace('$(id -u)', '0').replace(
                '$(cat /sys/class/dmi/id/product_name 2>/dev/null)', 'MacBookPro14,3')
            script = script.replace('[[ $root == / || $root == /mnt ]]', 'true')
            script = script.replace('nix flake lock "$flake"', 'true')

            def prepare():
                return subprocess.run(['bash', '-c', script, 'test', '--root', tmp],
                                      env=dict(os.environ, MBP_TEMPLATE=str(ROOT / 'templates/official-install'),
                                               MBP_SOURCE=str(source)), capture_output=True)
            for _ in range(2):
                run = prepare()
                self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('path:./mbp143-source', (cfg / 'flake.nix').read_text())
            (source / 'flake.lock').write_text('changed')
            self.assertNotEqual(prepare().returncode, 0)
            self.assertEqual((cfg / 'mbp143-source/flake.lock').read_text(), '{}')
