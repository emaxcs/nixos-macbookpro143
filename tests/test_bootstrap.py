"""Run prepare against a synthetic host, with no root, Nix or firmware access."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Bootstrap(unittest.TestCase):
    def test_prepare_pinned_and_refuse_drift(self):
        for mode in ('--wifi', '--full', '--gnome-touchid'):
            with self.subTest(mode=mode):
                self.check_profile(mode)

    def test_fr_profiles(self):
        for rev in (2, 5, 258, 514, 770):
            with self.subTest(rev=rev):
                self.check_profile('--full', rev)

    def test_invalid_fr_profiles(self):
        script = ROOT / 'scripts/bootstrap.sh'
        opts = ['--full', '--country', 'FR', '--nvram', 'file']
        for args in [opts + ['--fr-regrev', '3'], ['--full', '--fr-regrev', '258'],
                     ['--wifi', '--country', 'FR', '--nvram', 'file', '--fr-regrev', '2'],
                     ['--full', '--country', 'DE', '--nvram', 'file', '--fr-regrev', '5'],
                     opts + ['--fr-regrev', '2', '--fr-regrev', '5']]:
            run = subprocess.run(['bash', script, *args], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(b'--fr-regrev', run.stderr)

    def check_profile(self, mode, rev=None):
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

            (source / 'modules').mkdir()
            (source / 'modules/gnome-touchid.nix').write_text('{}')

            nvram = ROOT / 'tests/fixtures/synthetic-nvram.txt'
            extra = ['fixture'] if mode == '--gnome-touchid' else []
            if rev:
                extra += ['--country', 'FR', '--nvram', str(nvram), '--fr-regrev', str(rev)]

            def prepare():
                return subprocess.run(['bash', '-c', script, 'test', '--root', tmp, mode] + extra,
                                      env=dict(os.environ, MBP_TEMPLATE=str(ROOT / 'templates/official-install'),
                                               MBP_SOURCE=str(source)), capture_output=True)
            if mode != '--wifi':
                self.assertNotEqual(prepare().returncode, 0)
                esp = root / 'boot/EFI/APPLE/EMBEDDEDOS'
                esp.mkdir(parents=True)
                (esp / 'combined.memboot').write_text('fixture')
                self.assertNotEqual(prepare().returncode, 0)
                (esp / 'FDRData').write_text('fixture')
            for _ in range(2):
                run = prepare()
                self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('path:./mbp143-source', (cfg / 'flake.nix').read_text())
            profile = 'base' if mode == '--wifi' else 'full'
            generated = (cfg / 'mbp143.nix').read_text()
            if rev:
                self.assertIn(f'wifi.frRegrev = {rev};', generated)
                self.assertEqual((cfg / 'mbp143-wifi.nvram').read_bytes(), nvram.read_bytes())
            else:
                self.assertNotIn('wifi.frRegrev', generated)
            self.assertNotIn('touchbar.enable = true;', (cfg / 'mbp143.nix').read_text())
            if mode == '--gnome-touchid':
                self.assertIn('touchId.enrollmentUser = "fixture";', (cfg / 'mbp143.nix').read_text())
            self.assertIn('mbp143.nixosModules.' + profile, (cfg / 'flake.nix').read_text())
            (source / 'flake.lock').write_text('changed')
            self.assertNotEqual(prepare().returncode, 0)
            self.assertEqual((cfg / 'mbp143-source/flake.lock').read_text(), '{}')
