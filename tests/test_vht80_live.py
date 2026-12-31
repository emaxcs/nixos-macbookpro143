# SPDX-License-Identifier: MIT
import contextlib
import io
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qualification"))
import vht80_live as live
from vht80_live import lab

HIGH = live.AP("02:00:00:00:00:01", 5500)
LOW = live.AP("00:11:22:33:44:55", 2437)
BASE = tuple(sorted([*range(0x1001, 0x100e), *range(0x1803, 0x180c),
                     *range(0x1903, 0x190c), *(0xd000 | c for c in live.vht80.FR_5G20),
                     *(b | c for c in (38, 46, 54, 62, 102, 110, 118, 126, 134)
                       for b in (0xd800, 0xd900))]))
WIDE = BASE + tuple(b | c for c in (42, 58, 106, 122)
                    for b in (0xe000, 0xe100, 0xe200, 0xe300))


class LiveEvidence(unittest.TestCase):
    def test_pins_are_only_temporary_and_removed_on_error(self):
        original, clone = "0"*36, "1"*36
        for ap, band, channel in [(LOW, "bg", "6"), (HIGH, "a", "100")]:
            with patch.object(live, "nm", return_value=clone) as cmd:
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    with live.pinned(original, ap) as uid:
                        self.assertEqual(uid, clone)
                        raise RuntimeError("interrupted")
                self.assertEqual(cmd.call_args_list[0].args[:5],
                                 ("connection", "clone", "--temporary", "uuid", original))
                self.assertEqual(cmd.call_args_list[2], call("connection", "modify", "--temporary",
                                 "uuid", clone, "connection.autoconnect", "no", "802-11-wireless.bssid",
                                 ap.address, "802-11-wireless.band", band, "802-11-wireless.channel", channel))
                cmd.assert_called_with("connection", "delete", "uuid", clone)

    def test_no_deletion_of_original_on_bad_clone_reply(self):
        with patch.object(live, "nm", return_value="0"*36) as cmd:
            with self.assertRaisesRegex(RuntimeError, "Unexpected temporary"):
                with live.pinned("0"*36, HIGH):
                    self.fail("unexpected activation")
            self.assertEqual(cmd.call_count, 2)

    def test_median_excludes_warmup_and_spans_both_windows(self):
        clock = [0.0]
        def wait(seconds):
            clock[0] += seconds
        with patch.object(live.time, "monotonic", side_effect=lambda: clock[0]), \
                patch.object(live.time, "sleep", side_effect=wait), \
                patch.object(live, "snapshot", return_value=(0xe06a, "")), \
                patch.object(live, "transfer", side_effect=["1", "120", "140", "130",
                                                           "2", "80", "65", "72"]), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(live.measure(HIGH, 2, WIDE, 90), (80, "130.00", "72.00"))
            self.assertAlmostEqual(clock[0], 10.0)

    def test_select_same_network_without_splitting_escaped_name(self):
        rows = ("*:5500 MHz:68:" + HIGH.address.replace(":", "\\:") + ":same\\:net\n"
                ":2437 MHz:90:" + LOW.address.replace(":", "\\:") + ":other\n"
                " :2437 MHz:50:" + LOW.address.replace(":", "\\:") + ":same\\:net\n")
        with patch.object(live, "nm", return_value=rows):
            self.assertEqual(live.select_aps(live.cached()), (HIGH, LOW))
            with self.assertRaises(RuntimeError):
                live.select_aps(list(live.cached())[:2])

    def test_5g_and_2g_data_and_privacy(self):
        for ap, ch, width, cf, center in ((HIGH, 100, 80, 5530, 106), (HIGH, 100, 40, 5510, 102),
                                           (LOW, 6, 20, 2437, 6)):
            info = f"channel {ch} ({ap.freq} MHz), width: {width} MHz, center1: {cf} MHz"
            link = f"Connected to {ap.address} (on test)\n SSID: PRIVATE\n signal: -56 dBm\n rx bitrate: 300.0 MBit/s"
            parsed, metrics = live.link_data(ap, info, link)
            self.assertEqual(parsed, (width, center, ch))
            self.assertNotIn(ap.address, metrics)
            self.assertNotIn("PRIVATE", metrics)
            with self.assertRaises(RuntimeError):
                live.link_data(ap, info, "Not connected.")

    def test_table_and_radar_guards(self):
        flags = {ch: 7 if ch <= 48 else 47 for ch in live.vht80.FR_5G20}
        with patch.object(lab, "dfs_flags", return_value=flags):
            live.verify_inventory(BASE, BASE, 0)
            for rev in lab.DFS_REVISIONS:
                live.verify_inventory(BASE, WIDE, rev)
            for rev, values in ((3, WIDE), (2, WIDE[:-1]), (2, WIDE[:-1] + (0xe39b,))):
                with self.assertRaises(RuntimeError):
                    live.verify_inventory(BASE, values, rev)
            flags[108] = 7
            with self.assertRaises(RuntimeError):
                live.verify_inventory(BASE, WIDE, 2)

    def test_transfer_bound_to_wifi_and_no_local_data(self):
        with patch.object(live, "run", side_effect=[b"200 20000000 0 1.000", b"200 1 4000000 0.500",
                b"200 100 0 1.000", subprocess.CalledProcessError(28, "curl")]) as run:
            self.assertEqual(live.transfer(False), "160.00")
            self.assertEqual(live.transfer(True), "64.00")
            self.assertTrue(live.transfer(False).startswith("NA"))
            self.assertTrue(live.transfer(False).startswith("NA"))
            for invocation in run.call_args_list:
                self.assertIn("if!" + live.IFACE, invocation.args)
                self.assertTrue(invocation.args[-1].startswith("https://speed.cloudflare.com/"))
            self.assertEqual(run.call_args_list[1].kwargs["data"], bytes(live.UP))

    def test_automatic_power_only(self):
        with patch.object(lab, "dcmd", side_effect=[struct.pack("<I", n) for n in (127, 0x8000007f, 50)]):
            live.auto_power()
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    live.auto_power()

    def test_roaming_invalidates_transfer(self):
        with patch.object(live, "snapshot", side_effect=[(0xe06a, ""), (0xd866, "")]), \
                patch.object(live, "transfer", return_value="100"), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "Width changed"):
                live.measure(HIGH, 2, WIDE, float("inf"))


class ManualTrial(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(lab, "stop_requested", False))
        for name in ("reference_table", "snapshot", "isolate", "enable", "verify_inventory",
                     "associate", "restore_connection", "verify_rules", "connected_table",
                     "transfer", "nm", "pinned"):
            setattr(self, name, stack.enter_context(patch.object(live, name)))
        for name in ("isolated", "country", "inventory", "set_fr"):
            setattr(self, name, stack.enter_context(patch.object(lab, name)))
        self.reference_table.return_value = BASE
        self.inventory.side_effect = lambda value: BASE if value == lab.FR0 else WIDE
        self.country.return_value = lab.FR0
        self.pinned.side_effect = lambda *args: contextlib.nullcontext("TEMP")
        self.snapshot.return_value = (0xe06a, "signal_dBm=-60")
        self.transfer.side_effect = AssertionError("manual mode must not generate speed-test traffic")

    def test_strict_cli_allowlist_and_band(self):
        for rev in (0, 2, 5, 258, 514, 770):
            self.assertEqual(live.manual_args(["--profile", str(rev)]), (rev, "5"))
            self.assertEqual(live.manual_args(["--profil", str(rev), "--band", "2.4"]), (rev, "2.4"))
        for args in (["--profile"], ["--profile", "3"], ["--profile", "258", "--band", "6"],
                     ["--profile", "-1"], ["--profile", "258", "--forever"]):
            with self.assertRaises(RuntimeError):
                live.manual_args(args)
        self.assertEqual(live.select_aps([(True, "X", 60, HIGH)], require_low=False), (HIGH, None))

    def test_one_profile_only_then_enter_restores(self):
        with patch.object(live.select, "select", return_value=([1], [], [])), \
                patch.object(sys, "stdin", io.StringIO("\n")):
            live.manual("ORIGINAL", HIGH, None, 258, "5")
        self.set_fr.assert_called_once_with(lab.PROFILES[258])
        self.associate.assert_called_once_with("TEMP", HIGH, 258)
        self.restore_connection.assert_called_once_with("ORIGINAL", HIGH, None, BASE, isolate_first=True)
        self.assertIn("width=80 MHz center=106 center_MHz=5530", self.out.getvalue())

    def test_timeout_after_ready_including_connection_setup_delay(self):
        clock = [0.0]
        def wait(read, write, exc, timeout):
            clock[0] += timeout
            return ([], [], [])
        self.associate.side_effect = lambda *args: clock.__setitem__(0, 13.0)
        self.snapshot.return_value = (0x1006, "signal_dBm=-65")
        with patch.object(live.select, "select", side_effect=wait), \
                patch.object(live, "boot_seconds", side_effect=lambda: clock[0]):
            live.manual("ORIGINAL", HIGH, LOW, 514, "2.4")
        self.assertEqual(clock[0], 313.0)
        self.associate.assert_called_once_with("TEMP", LOW, 514)
        self.restore_connection.assert_called_once_with("ORIGINAL", HIGH, LOW, BASE, isolate_first=True)

    def test_control_does_not_change_revision(self):
        with patch.object(live, "manual_window"):
            live.manual("ORIGINAL", HIGH, LOW, 0, "5")
            self.pinned.assert_not_called()
            self.restore_connection.assert_not_called()
            live.manual("ORIGINAL", HIGH, LOW, 0, "2.4")
        self.isolate.assert_not_called()
        self.set_fr.assert_not_called()
        self.restore_connection.assert_called_once_with("ORIGINAL", HIGH, LOW, BASE, isolate_first=False)

    def test_interrupt_and_rollback_on_association_error(self):
        with patch.object(live.select, "select", side_effect=lambda *a: (lab.request_stop(), [], [])):
            live.manual("ORIGINAL", HIGH, LOW, 2, "5")
        self.restore_connection.assert_called_once()
        lab.stop_requested = False
        self.associate.side_effect = live.LinkError("Disconnected")
        with self.assertRaises(live.LinkError):
            live.manual("ORIGINAL", HIGH, LOW, 770, "5")
        self.assertEqual(self.restore_connection.call_count, 2)

    def test_terminal_loss_cannot_interrupt_restore(self):
        with patch("builtins.print", side_effect=OSError("closed")):
            live.manual("ORIGINAL", HIGH, LOW, 5, "5")
        self.assertTrue(lab.stop_requested)
        self.restore_connection.assert_called_once()

    def test_channel_drift_ends_manual_session(self):
        self.snapshot.side_effect = [(0xd866, ""), (0xe06a, ""), (0xd866, "")]
        with patch.object(live, "boot_seconds", side_effect=[0, 5]), \
                self.assertRaisesRegex(RuntimeError, "channel changed"):
            live.manual("ORIGINAL", HIGH, LOW, 258, "5")
        self.restore_connection.assert_called_once()

    def test_require_exact_mac_channel_before_inviting_speedtest(self):
        for spec in (0xd866, 0xe16a, 0xe02a):
            self.snapshot.return_value = (spec, "")
            with self.assertRaisesRegex(RuntimeError, "expected 100/80 center 106"):
                live.manual("ORIGINAL", HIGH, LOW, 2, "5")
        self.assertNotIn("Speedtest", self.out.getvalue())
        self.assertNotIn("Ready.", self.out.getvalue())
        self.assertEqual(self.restore_connection.call_count, 3)


class RadioRecovery(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        for name in ("country", "block", "radio", "inventory", "isolated",
                     "global_fr", "dfs_reference"):
            setattr(self, name, stack.enter_context(patch.object(lab, name)))
        self.country.return_value = lab.FR0
        self.inventory.return_value = BASE
        stack.enter_context(patch.object(live.time, "sleep"))

    def test_idle_mpc_does_not_prevent_recovery(self):
        self.radio.side_effect = [5, 4, 4]
        with patch.object(live, "nm", side_effect=["", "20 (unavailable)", "30 (disconnected)"]) as nm:
            live.enable(0, BASE, LOW, restoring=True)
        self.block.assert_called_once_with(False)
        self.assertIn("radio=0x4 SW=0 MPC=1", self.out.getvalue())
        self.assertIn(call("device", "set", live.IFACE, "autoconnect", "no", "managed", "yes"),
                      nm.call_args_list)

    def test_all_candidates_handoff_while_idle(self):
        self.radio.return_value = 4
        self.inventory.return_value = WIDE
        for rev in lab.DFS_REVISIONS:
            self.country.return_value = lab.PROFILES[rev]
            with patch.object(live, "verify_rules"), patch.object(
                    live, "nm", side_effect=["", "30 (disconnected)", "no", "no"]):
                live.enable(rev, WIDE, LOW)

    def test_non_idle_blocks_remain_fatal(self):
        for bits in (1, 2, 5, 8, 12, 16, 0x80000000):
            self.radio.return_value = bits
            with patch.object(live, "nm") as nm, self.assertRaisesRegex(RuntimeError, "mask="):
                live.enable(0, BASE, LOW, restoring=True)
            nm.assert_not_called()

    def test_revision_and_radio_reported_separately(self):
        self.radio.return_value = 4
        self.country.return_value = lab.PROFILES[2]
        with patch.object(live, "nm") as nm, self.assertRaisesRegex(RuntimeError, "country changed.*rev=2"):
            live.enable(0, BASE, LOW, restoring=True)
        nm.assert_not_called()

    def test_idle_only_permitted_before_association(self):
        self.radio.return_value = 4
        with patch.object(live, "transfer") as transfer, self.assertRaisesRegex(RuntimeError, "associated radio"):
            live.measure(HIGH, 0, BASE, float("inf"))
        transfer.assert_not_called()

    def test_recover_original_profile_if_bss_cache_missed(self):
        self.radio.return_value = 0
        with patch.object(live, "nm", side_effect=["30 (disconnected)", "", "ORIGINAL",
                         "ORIGINAL", "100 (connected)", "", "yes"]) as cmd, \
                patch.object(live, "associate", side_effect=live.LinkError("missing BSS")), \
                patch.object(live, "snapshot", side_effect=live.LinkError("Different BSS")):
            self.assertFalse(live.restore_connection("ORIGINAL", HIGH, LOW, BASE, isolate_first=False))
            self.assertIn(call("connection", "up", "uuid", "ORIGINAL", "ifname", live.IFACE),
                          cmd.call_args_list)
            self.assertIn(call("device", "set", live.IFACE, "autoconnect", "yes"), cmd.call_args_list)


class Campaign(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        for name in ("isolate", "enable", "associate", "connected_table", "verify_rules",
                     "verify_inventory", "nm", "snapshot", "measure"):
            setattr(self, name, stack.enter_context(patch.object(live, name)))
        for name in ("country", "set_fr", "inventory", "isolated", "global_fr", "dfs_reference",
                     "current_spec", "vendor"):
            setattr(self, name, stack.enter_context(patch.object(lab, name)))
        self.vendor.return_value = struct.pack("<69I", 68, *BASE)
        self.current_spec.return_value = 0xd866
        self.rev = lab.FR0
        self.country.side_effect = lambda: self.rev
        self.set_fr.side_effect = lambda value: setattr(self, "rev", value)
        self.inventory.side_effect = lambda value: BASE if value == lab.FR0 else WIDE
        self.measure.return_value = (40, "100", "80")
        self.nm.return_value = "yes"
        stack.enter_context(patch.object(live, "pinned", side_effect=lambda u, a: contextlib.nullcontext("TEMP")))

    def test_bad_first_low_band_does_not_skip_other_profiles(self):
        self.associate.side_effect = [live.LinkError("Different BSS")] + [None] * 12
        with self.assertRaisesRegex(RuntimeError, "Incomplete links"):
            live.campaign("PRIVATE", HIGH, LOW, True)
        self.assertIn("Link samples=13/14", self.out.getvalue())
        self.assertEqual(self.set_fr.call_count, 10)
        self.assertEqual(self.rev, lab.FR0)

    def test_all_links_and_rollback(self):
        live.campaign("PRIVATE", HIGH, LOW, True)
        self.assertEqual(self.set_fr.call_args_list, [call(lab.PROFILES[r])
                         for rev in lab.DFS_REVISIONS for r in (rev, 0)])
        self.assertEqual(self.measure.call_count, 14)
        self.assertEqual(self.rev, lab.FR0)
        self.assertIn("Link samples=14/14 complete_speed_pairs=14", self.out.getvalue())
        self.assertNotIn("PRIVATE", self.out.getvalue())
        self.associate.assert_called_with("PRIVATE", HIGH, 0, restoring=True)

    def test_resume_measures_candidates_first_and_keeps_final_reference(self):
        self.snapshot.return_value = (0xd866, "metrics")
        live.campaign("PRIVATE", HIGH, LOW, True, resume=True)
        self.assertEqual([(c.args[1], c.args[0]) for c in self.measure.call_args_list],
                         [(rev, ap) for rev in (2, 5, 258, 514, 770) for ap in (HIGH, LOW)]
                         + [(0, LOW), (0, HIGH)])
        self.assertIn("Link samples=12/12", self.out.getvalue())

    def test_first_failure_is_preserved_if_recovery_fails(self):
        self.enable.side_effect = [RuntimeError("trial failed"), RuntimeError("restore failed")]
        with self.assertRaisesRegex(lab.RestoreError, "restore failed"):
            live.campaign("PRIVATE", HIGH, LOW, True)
        self.assertIn("Initial failure before recovery: trial failed", self.out.getvalue())

    def test_standard_control_never_sets_country_or_radio(self):
        live.campaign("PRIVATE", HIGH, LOW, False)
        self.isolate.assert_not_called()
        self.set_fr.assert_not_called()
        self.assertEqual(self.measure.call_count, 2)
        self.associate.assert_called_with("PRIVATE", HIGH, 0, restoring=True)

    def test_failure_after_switch_restores_before_reconnecting(self):
        self.measure.side_effect = [(40, "100", "80"), (20, "50", "30"), RuntimeError("link")]
        with self.assertRaisesRegex(RuntimeError, "link"):
            live.campaign("PRIVATE", HIGH, LOW, True)
        self.assertEqual(self.rev, lab.FR0)
        self.assertIn("Link samples=2/14", self.out.getvalue())
        self.assertIn("not_completed=12", self.out.getvalue())
        self.enable.assert_called_with(0, BASE, LOW, restoring=True)
        self.associate.assert_called_with("PRIVATE", HIGH, 0, restoring=True)

    def test_unverified_rollback_must_not_reenable_radio(self):
        self.inventory.side_effect = None
        self.inventory.return_value = WIDE
        with self.assertRaises(lab.RestoreError):
            live.campaign("PRIVATE", HIGH, LOW, True)
        self.enable.assert_not_called()
        self.assertNotIn("autoconnect restored", self.out.getvalue())
