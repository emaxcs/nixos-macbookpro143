import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "prepare-nvram.sh"


class NvramPreparationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.txt"
        self.original = "vendid=0x14e4\ndevid=0x43ba\nmacaddr=xx:xx:xx:xx:xx:xx\nboardflags=0x1234\n"
        self.source.write_text(self.original)
        self.out = self.root / "prepared.txt"

    def run_prepare(self, mac):
        return subprocess.run(
            ["bash", str(SCRIPT), "--source", str(self.source), "--output",
             str(self.out), "--mac", mac], capture_output=True, text=True, check=False
        )

    def test_only_mac_changes(self):
        result = self.run_prepare("00:11:22:33:44:55")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.source.read_text(), self.original)
        self.assertEqual(self.out.read_text(), self.original.replace("xx:xx:xx:xx:xx:xx", "00:11:22:33:44:55"))
        self.assertNotIn("00:11:22:33:44:55", result.stdout)

    def test_placeholder_rejected(self):
        self.assertNotEqual(self.run_prepare("00:90:4c:00:00:00").returncode, 0)
        self.assertFalse(self.out.exists())

    def test_duplicate_rejected(self):
        self.source.write_text(self.original + "macaddr=xx:xx:xx:xx:xx:xx\n")
        self.assertNotEqual(self.run_prepare("00:11:22:33:44:55").returncode, 0)

    def test_existing_file_not_overwritten(self):
        self.out.write_text("existing")
        self.assertNotEqual(self.run_prepare("00:11:22:33:44:55").returncode, 0)
        self.assertEqual(self.out.read_text(), "existing")

    def test_wrong_device_rejected(self):
        self.source.write_text(self.original.replace("0x43ba", "0x43a0"))
        self.assertNotEqual(self.run_prepare("00:11:22:33:44:55").returncode, 0)
