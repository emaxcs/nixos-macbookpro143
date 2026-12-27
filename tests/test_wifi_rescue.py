import subprocess
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "wifi-rescue.sh"


class WifiRescueTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            ["bash", str(SCRIPT), *args], capture_output=True, text=True, check=False
        )

    def test_help_without_root(self):
        result = self.invoke("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--nvram", result.stdout)

    def test_unknown_option_rejected(self):
        self.assertNotEqual(self.invoke("--unknown").returncode, 0)

    def test_missing_nvram_argument(self):
        result = self.invoke("--nvram")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("local file", result.stderr)


if __name__ == "__main__":
    unittest.main()
