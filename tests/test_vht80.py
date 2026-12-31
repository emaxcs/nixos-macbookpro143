# SPDX-License-Identifier: MIT
import contextlib
import io
import struct
import unittest
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vht80", ROOT / "qualification/vht80.py")
vht = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vht)


class VHT80(unittest.TestCase):
    def test_read_only(self):
        for key in ("country", "chanspec", "chanspecs", *vht.SCALARS):
            req = vht.request(key)
            self.assertEqual(struct.unpack_from("<5I", req), (262, len(req) - 20, 20, 0, 0))
            self.assertLessEqual(len(req), 2048)
            self.assertTrue(req[20:].startswith(key.encode() + b"\0"))
        self.assertEqual(vht.request("bw_cap")[27:31], struct.pack("<I", 1))
        self.assertRaises(ValueError, vht.request, "other")
        self.assertRaises(ValueError, vht.request, "per_chan_info", 0xe06a)

    def test_vendor_reply(self):
        data = struct.pack("<4si4s", b"FR", 0, b"FR")
        raw = struct.pack("<HH", 16, 2) + data + struct.pack("<HHHxx", 6, 1, 12)
        self.assertEqual(vht.country(vht.reply(raw, 12)), "country_abbrev=FR ccode=FR rev=0")
        for broken in (raw[:-1], raw + raw, raw[16:], b"\0" * 4, raw[:4], raw[:-4] + b"\0" * 4):
            self.assertRaises(ValueError, vht.reply, broken, 12)
        self.assertRaises(ValueError, vht.specs, struct.pack("<II", 20, 1))
        self.assertEqual(vht.country(struct.pack("<4si4s", b"FR", -1, b"\n~")), "country_abbrev=FR ccode=? rev=-1")

    def test_d11ac(self):
        for i, primary in enumerate(vht.TARGET):
            self.assertEqual(vht.decode(0xe06a + 256 * i), (80, 106, primary))
            self.assertEqual(vht.decode(0xd000 | primary), (20, primary, primary))
        self.assertEqual(vht.decode(0xd866), (40, 102, 100))
        self.assertEqual(vht.decode(0xd96e), (40, 110, 112))
        self.assertEqual(vht.decode(0x1006), (20, 6, 6))
        for bad in (0x2006, 0xe46a, 0xf06a, 0xda66, 0xd000, 0x1000):
            self.assertIsNone(vht.decode(bad))

    def test_inventory_preserves_sidebands(self):
        table = vht.channel_inventory([0x1903, 0x1807, 0xd064, 0xd064, 0xe06a, 0xe36a, 0xffff])
        self.assertEqual(table[(2, 40)], {(5, 3), (5, 7)})
        self.assertEqual(table[(5, 20)], {(100, 100)})
        self.assertEqual(table[(5, 80)], {(100, 106), (112, 106)})
        self.assertEqual(len(table), 3)

    def test_discard_changed_country(self):
        replies = iter([struct.pack("<4si4s", b"FR", 0, b"FR"),
                        struct.pack("<I", 0), struct.pack("<I", 0xd866),
                        struct.pack("<4si4s", b"FR", 1, b"FR")])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaisesRegex(ValueError, "country changed"):
                vht.report(lambda key: next(replies))
        self.assertEqual(out.getvalue(), "")

    def test_does_not_invent_missing_channels(self):
        queried = []
        def query(key, arg=None):
            if key == "country":
                return struct.pack("<4si4s", b"FR", 0, b"FR")
            if key == "chanspecs":
                return struct.pack("<III", 2, 0xd064, 0xd866)
            if key == "chanspec":
                return struct.pack("<I", 0xd866)
            if key == "per_chan_info":
                queried.append(arg)
            raise ValueError("unavailable")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vht.report(query)
        self.assertEqual(queried, [0xd064])
        self.assertIn("raw80=0 center106=0", out.getvalue())
        self.assertIn("width=40 center=102 primary=100", out.getvalue())

    def test_observation_patch(self):
        added = "\n".join(line for line in (ROOT / "packages/brcmfmac-vht80-diag.patch")
                          .read_text().splitlines() if line.startswith("+"))
        self.assertNotRegex(added, r"iovar_\w+_set|_cmd_\w+_set|memcpy_toio|_RAW|%pM|WRITE_ONCE")
        self.assertNotRegex(added, r"->(?:orig_)?flags\s*[&^|+\-]?=")
        # Only read the flag in the two tests for the original and current masks.
        accesses = [line.strip() for line in added.splitlines() if "CHAN_NO_80MHZ" in line]
        self.assertEqual(len(accesses), 2)
        self.assertTrue(all("if (" in line and " & IEEE80211_CHAN_NO_80MHZ)" in line
                            for line in accesses))
        for tag in ("before_register", "registered", "before_country", "after_country",
                    "associated", "host_transfer", "bands_built", "reg_enter", "assoc_flags"):
            self.assertIn(tag, added)


class PowerReads(unittest.TestCase):
    def setUp(self):
        self.data = {
            "country": struct.pack("<4si4s", b"FR", 0, b"FR"),
            "chanspec": struct.pack("<I", 0xd866),
            "chanspecs": struct.pack("<III", 2, 0xd064, 0xd866),
            "txpwr_target_max": struct.pack("<iH4bB", 1, 0xd866, 53, 54, 55, 0, 3),
            "chanspec_txpwr_max": struct.pack("<HHIHBxHBx", 1, 16, 2, 0xd064, 48, 0xd866, 55),
        }

    def test_only_get_var_and_no_channel_argument(self):
        for name in vht.POWER:
            req = vht.request(name)
            self.assertEqual(struct.unpack_from("<5I", req), (262, len(req) - 20, 20, 0, 0))
            self.assertEqual(req[20:], name.encode().ljust(len(req) - 20, b"\0"))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vht.power_report(self.data.get)
        self.assertIn("target_dBm=13.25,13.5,13.75", out.getvalue())
        self.assertIn("entries=2/2 current_raw=55", out.getvalue())

    def test_invalid_or_unknown_tables(self):
        table = self.data["chanspec_txpwr_max"]
        for malformed in (table[:-1], b"\2" + table[1:], table[:8] + table[8:12]*2,
                          table[:2] + b"\x00\x00" + table[4:]):
            with self.assertRaises(ValueError):
                vht.power_table(malformed, (0xd064, 0xd866))
        with self.assertRaises(ValueError):
            vht.power_table(table, (0xd064,))

    def test_missing_telemetry_is_not_zero(self):
        def query(name):
            if name == "chanspec_txpwr_max":
                raise vht.subprocess.CalledProcessError(1, [], stderr=b"Invalid exchange (-52)\n")
            if name == "txpwr_target_max":
                return struct.pack("<iH4bB", 1, 0xd064, 50, 50, 50, 0, 3)
            return self.data[name]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vht.power_report(query)
        self.assertIn("unavailable error=-52", out.getvalue())
        self.assertNotIn("target_dBm=", out.getvalue())

    def test_roam_discards_sample(self):
        chans = iter([self.data["chanspec"], struct.pack("<I", 0xd064)])
        with contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(ValueError):
            vht.power_report(lambda key: next(chans) if key == "chanspec" else self.data[key])
        self.assertEqual(out.getvalue(), "")

    def test_incomplete_or_stale_targets_are_never_reported_as_power(self):
        for version, spec, count in [(0, 0xd064, 3), (0, 0xd866, 0),
                                     (0, 0xd866, 5), (500, 0xd866, 3)]:
            data = struct.pack("<iH4bB", version, spec, 51, 52, 53, 54, count)
            self.assertNotIn("target_dBm", vht.target_report(data, 0xd866))

    def test_boundary_bytes_are_diagnostic_only_and_unused_cores_ignored(self):
        for bad in (-128, -127, 127):
            data = struct.pack("<iH4bB", 0, 0xd866, 53, bad, 55, 9, 3)
            result = vht.target_reading(data, 0xd866)
            self.assertFalse(result.valid)
            self.assertIn(f"raw_i8=53,{bad},55 invalid_core_index=1", result.summary)
            self.assertNotIn("dBm", result.summary)
            self.assertNotIn("raw_i8", vht.target_report(data, 0xd064))
        data = struct.pack("<iH4bB", 0, 0xd866, 53, 54, 55, -128, 3)
        self.assertTrue(vht.target_reading(data, 0xd866).valid)
