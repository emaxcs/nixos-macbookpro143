"""Fixture tests: no hardware, privileges or writes to host sysfs."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "health.sh"


class HealthTest(unittest.TestCase):
    def run_case(self, model="MacBookPro14,3", product="8600", guard=None, placeholder=False):
        with tempfile.TemporaryDirectory() as root:
            def write(path, value):
                p = Path(root) / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(value + "\n")
            write("class/dmi/id/product_name", model)
            if product:
                write("bus/usb/devices/1-1/idVendor", "05ac")
                write("bus/usb/devices/1-1/idProduct", product)
            if guard is not None:
                write("module/apple_ibridge/parameters/skip_acpi_power", guard)
            if placeholder:
                write("class/net/wlan0/wireless/dummy", "")
                write("class/net/wlan0/address", "00:90:4c:00:00:00")
            return subprocess.run(
                ["bash", str(SCRIPT)], env={**os.environ, "MBP_SYSFS": root},
                text=True, capture_output=True, check=False,
            )

    def test_normal(self):
        r = self.run_case(guard="1")
        self.assertEqual(r.returncode, 0)
        self.assertIn("freeze guard pinned", r.stdout)

    def test_wrong_model(self):
        self.assertEqual(self.run_case(model="MacBookPro14,2").returncode, 2)

    def test_recovery(self):
        self.assertIn("recovery", self.run_case(product="1281").stdout)
        self.assertEqual(self.run_case(product="1281").returncode, 1)

    def test_missing_t1(self):
        self.assertEqual(self.run_case(product=None).returncode, 1)

    def test_unsafe_guard(self):
        self.assertEqual(self.run_case(guard="0").returncode, 1)

    def test_placeholder_privacy(self):
        r = self.run_case(placeholder=True)
        self.assertIn("placeholder MAC", r.stdout)
        self.assertNotIn("00:90:4c:00:00:00", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
