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
