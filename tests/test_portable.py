from pathlib import Path
import tempfile
import unittest
from portable.sources import source, linux, tree_hash


class Integrity(unittest.TestCase):
    def test_bad_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = root / 'file'
            f.write_bytes(b'wrong')
            with self.assertRaises(SystemExit):
                source('audio-src', root, False)
            with self.assertRaises(SystemExit):
                linux('6.18.70', f, False)
            with self.assertRaises(SystemExit):
                linux('6.13', f, False)
            before = tree_hash(root)
            f.chmod(0o755)
            self.assertNotEqual(before, tree_hash(root))
            (root / 'link').symlink_to('file')
            with self.assertRaises(SystemExit):
                tree_hash(root)
