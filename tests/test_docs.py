from pathlib import Path
import re
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


class Documents(unittest.TestCase):
    def test_internal_links(self):
        for doc in [*ROOT.glob('*.md'), *ROOT.glob('docs/*.md'), *ROOT.glob('release/*.md')]:
            for link in re.findall(r'\]\(([^)\s]+)\)', doc.read_text()):
                path = unquote(link.partition('#')[0])
                if not path or '://' in path or path.startswith('mailto:'):
                    continue
                target = (doc.parent / path).resolve()
                self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (doc.name, link))

    def test_public_bootstrap_uses_sha256_compatible_archive(self):
        ref = 'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap'
        for name in ('README.md', 'README.en.md', 'docs/OFFLINE.md', 'docs/OFFLINE.en.md'):
            commands = re.findall(r"'([^']+#bootstrap)'", (ROOT / name).read_text())
            self.assertTrue(commands, name)
            self.assertEqual(set(commands), {ref}, name)
