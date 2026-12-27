"""Regression tests for the exact-context adapter (synthetic inputs)."""
from pathlib import Path
import tempfile
import subprocess
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/adapt-cs8409-patch.py"
INPUT = (
    '@@ -19,198 +19,204 @@\n #include "../generic.h"\n'
    '@@ -342,6 +368,147 @@\n \tunsigned int build_ctrl_done:1;\n'
)

class AdapterTests(unittest.TestCase):
    def adapt(self, series, content):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "in.diff"
            dest = Path(d) / "out.diff"
            src.write_text(content)
            r = subprocess.run(["python3", str(SCRIPT), series, str(src), str(dest)],
                               capture_output=True, text=True, check=False)
            return r, dest.read_text() if dest.exists() else None

    def test_73(self):
        r, output = self.adapt("7.3", INPUT)
        self.assertEqual(r.returncode, 0)
        self.assertIn("speaker_muted", output)
        self.assertNotIn("delay_jack_detect", output)
        self.assertIn("@@ -342,7 +368,148 @@", output)

    def test_74(self):
        r, output = self.adapt("7.4", INPUT)
        self.assertEqual(r.returncode, 0)
        self.assertIn("delay_jack_detect", output)
        self.assertIn("@@ -342,8 +368,149 @@", output)

    def test_changed_upstream(self):
        r, output = self.adapt("7.4", INPUT.replace("../generic.h", "../changed.h"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIsNone(output)

if __name__ == "__main__":
    unittest.main(verbosity=2)
