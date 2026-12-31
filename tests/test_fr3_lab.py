# SPDX-License-Identifier: MIT
import contextlib
import io
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qualification"))
import fr3_lab as lab


class Comparison(unittest.TestCase):
    def setUp(self):
        for name in ("global_fr", "isolated", "set_fr", "inventory", "country", "channel_flags"):
            mock = patch.object(lab, name)
            setattr(self, name, mock.start())
            self.addCleanup(mock.stop)
        self.channel_flags.return_value = "0xf,0xf,0x2f,0x2f"
        self.current = lab.FR0
        self.set_fr.side_effect = lambda value: setattr(self, "current", value)
        self.country.side_effect = lambda: self.current
        self.baseline = (0xd064, 0xd866)
        self.wide = (0xe06a, 0xe16a, 0xe26a, 0xe36a)
        self.output = io.StringIO()
        redirect = contextlib.redirect_stdout(self.output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def test_roundtrip(self):
        self.inventory.side_effect = [self.wide, self.baseline]
        lab.matrix(self.baseline, lab.MODES["--compare-offline"])
        self.assertEqual(self.set_fr.call_args_list, [call(lab.PROFILES[3]), call(lab.FR0)])
        self.assertIn("primary106=100,104,108,112", self.output.getvalue())

    def test_matrix_checks_every_restore(self):
        trials = lab.MODES["--matrix-offline"]
        self.assertEqual(trials, (1, 2, 3, 4, 5, 245, 256, 257, 258, 259, 260, 261,
                                  512, 513, 514, 515, 768, 769, 770, 771))
        self.inventory.side_effect = [self.wide, self.baseline] * len(trials)
        lab.matrix(self.baseline, trials)
        expected = [call(lab.PROFILES[r]) for rev in trials for r in (rev, 0)]
        self.assertEqual(self.set_fr.call_args_list, expected)
        self.assertEqual(self.inventory.call_args_list, expected)
        self.assertIn("Identical chanspecs: 1,2,3", self.output.getvalue())

    def test_explicit_error_rechecked_before_next(self):
        refused = subprocess.CalledProcessError(204, [], stderr=b"Invalid exchange (-52)\n")
        def set_value(value):
            if value == lab.PROFILES[4]:
                raise refused
            self.current = value
        self.set_fr.side_effect = set_value
        self.inventory.side_effect = [self.baseline, self.wide, self.baseline]
        lab.matrix(self.baseline, (4, 5))
        self.assertIn("FR/4 set_error=-52 FR/0=restored", self.output.getvalue())
        self.assertIn("FR/5 total=4", self.output.getvalue())
        self.assertEqual(self.inventory.call_args_list,
                         [call(lab.FR0), call(lab.PROFILES[5]), call(lab.FR0)])

    def test_failed_write_aborts_after_restore(self):
        self.set_fr.side_effect = [OSError(), None]
        self.inventory.return_value = self.baseline
        with self.assertRaises(OSError):
            lab.matrix(self.baseline, (1, 2))
        self.assertEqual(self.set_fr.call_args_list, [call(lab.PROFILES[1]), call(lab.FR0)])

    def test_failed_measurement_still_restores(self):
        self.inventory.side_effect = [ValueError(), self.baseline]
        with self.assertRaises(ValueError):
            lab.compare(self.baseline, 3)
        self.set_fr.assert_called_with(lab.FR0)

    def test_incomplete_restore_fails_even_for_same_count(self):
        self.inventory.side_effect = [self.wide, (0xd064, 0xd96e)]
        with self.assertRaises(lab.RestoreError):
            lab.matrix(self.baseline, (3, 5))
        self.assertEqual(self.set_fr.call_count, 2)

    def test_no_write_without_block(self):
        self.isolated.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            lab.compare(self.baseline, 3)
        self.set_fr.assert_not_called()

    def test_no_write_after_stop_or_timeout(self):
        with patch.object(lab, "stop_requested", True), self.assertRaises(RuntimeError):
            lab.matrix(self.baseline, (2,))
        with patch.object(lab.time, "monotonic", side_effect=[0, 91]), self.assertRaises(RuntimeError):
            lab.matrix(self.baseline, (3,))
        self.set_fr.assert_not_called()

    def test_no_write_if_country_changed(self):
        self.current = lab.PROFILES[3]
        with self.assertRaises(RuntimeError):
            lab.matrix(self.baseline, (1, 2))
        self.set_fr.assert_not_called()


class Commands(unittest.TestCase):
    def test_writes(self):
        with patch.object(lab, "dcmd") as send:
            for country, revision in [(b"FR", 6), (b"FR", -1), (b"DE", 3), (b"FR", 204)]:
                with self.assertRaises(RuntimeError):
                    lab.set_fr(struct.pack("<4si4s", country, revision, country))
            send.assert_not_called()
            lab.block(True)
            send.assert_called_with(38, struct.pack("<I", 0x10001), True)
            for rev, value in lab.PROFILES.items():
                lab.set_fr(value)
                send.assert_called_with(263, b"country\0" + struct.pack("<4si4s", b"FR", rev, b"FR"), True)
            lab.block(False)
            send.assert_called_with(38, struct.pack("<I", 0x10000), True)

    def test_apple_reference_and_ht40(self):
        self.assertEqual(len(lab.public_apple_entries()), 79)
        text = lab.describe([0x1903, 0x1807, 0xd064, 0xe06a])
        self.assertIn("counts=0/2/1/0/1", text)
        self.assertIn("apple_shared=2/79 extra_specs=2", text)

    def test_inventory_rejects_mismatch_and_duplicates(self):
        with patch.object(lab, "isolated"), patch.object(lab, "country") as country, \
                patch.object(lab, "vendor") as vendor:
            country.return_value = lab.FR0
            with self.assertRaises(RuntimeError):
                lab.inventory(lab.PROFILES[3])
            vendor.assert_not_called()
            vendor.return_value = struct.pack("<III", 2, 0xd064, 0xd064)
            with self.assertRaises(RuntimeError):
                lab.inventory(lab.FR0)

    def test_channel_flags_only_for_measured_constituents(self):
        with patch.object(lab, "vendor", side_effect=[struct.pack("<I", 15),
                subprocess.CalledProcessError(1, [])]) as vendor:
            self.assertEqual(lab.channel_flags((0xd064, 0xd06c, 0xe06a)), "0xf,-,?,-")
            self.assertEqual(vendor.call_count, 2)
            for args in vendor.call_args_list:
                self.assertEqual(struct.unpack_from("<5I", args.args[0]), (262, 32, 20, 0, 0))


class Reconnection(unittest.TestCase):
    """No system command or device access, including on the failure paths."""

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        for name in ("global_fr", "NET", "Path", "nm", "dcmd", "run", "block", "matrix",
                     "inventory", "country", "radio"):
            setattr(self, name, stack.enter_context(patch.object(lab, name)))
        stack.enter_context(patch.object(lab.time, "sleep"))
        stack.enter_context(patch.object(lab.signal, "signal"))
        stack.enter_context(patch.object(lab.os, "uname")).return_value.release = "6.18.70"
        stack.enter_context(patch.object(sys, "argv", ["fr3_lab", "--matrix-offline"]))
        self.Path.return_value.read_text.return_value = "MacBookPro14,3"
        pci = self.NET / "device"
        (pci / "driver").resolve.return_value.name = "brcmfmac"
        (pci / "net").iterdir.return_value = [pci / "net" / lab.IFACE]
        (pci / "vendor").read_text.side_effect = lab.vht80.BOARD
        self.dcmd.return_value = b"7.35.177.61 (r598657) FWID 01-ea662a8c"
        self.radio.return_value = 0
        self.country.return_value = lab.FR0
        self.inventory.return_value = (0xd064, 0xd866)
        self.nm.side_effect = lambda *args: {
            "GENERAL.NM-MANAGED": "yes", "GENERAL.CON-UUID": "0"*36,
            "GENERAL.STATE": "100 (connected)"}.get(args[1], "")

    def test_restoration_error_keeps_block(self):
        self.matrix.side_effect = lab.RestoreError()
        with self.assertRaises(lab.RestoreError):
            lab.main()
        self.block.assert_called_once_with(True)
        self.assertNotIn(call("device", "set", lab.IFACE, "managed", "yes"), self.nm.call_args_list)

    def test_timeout_checks_baseline_again_before_reconnect(self):
        self.matrix.side_effect = subprocess.TimeoutExpired("iw", 6)
        with self.assertRaises(subprocess.TimeoutExpired):
            lab.main()
        self.assertEqual(self.inventory.call_args_list, [call(lab.FR0), call(lab.FR0)])
        self.assertEqual(self.block.call_args_list, [call(True), call(False)])
        self.assertIn(call("device", "set", lab.IFACE, "managed", "yes"), self.nm.call_args_list)

    def test_baseline_mismatch_blocks_reconnect(self):
        self.matrix.side_effect = ValueError()
        self.inventory.side_effect = [(0xd064,), (0xd068,)]
        with self.assertRaisesRegex(RuntimeError, "Baseline changed"):
            lab.main()
        self.block.assert_called_once_with(True)

    def test_wrong_firmware_never_disconnects(self):
        self.dcmd.return_value = b"7.35.177.61 (r598657) FWID unrelated"
        with self.assertRaisesRegex(RuntimeError, "Wrong firmware"):
            lab.main()
        self.nm.assert_not_called()
        self.block.assert_not_called()


class DfsComparison(unittest.TestCase):
    rules = [b"global", b"country FR: DFS-ETSI",
             b" (5150 - 5250 @ 80), (N/A, 23), (N/A), NO-OUTDOOR, AUTO-BW",
             b" (5250 - 5350 @ 80), (N/A, 20), (0 ms), NO-OUTDOOR, DFS, AUTO-BW",
             b" (5470 - 5725 @ 160), (N/A, 26), (0 ms), DFS",
             b"", b"phy#1", b"country 99: DFS-UNSET",
             b" (5460 - 5860 @ 160), (6, 20), (N/A)"]
    radar = {52, 56, 60, 64, 100, 104, 108, 112, 116, 120, 124, 128, 132, 136, 140}

    def test_fr_global_only(self):
        self.assertEqual(lab.dfs_reference(self.rules), self.radar)
        for rules in [self.rules[:4], self.rules[:4] + [self.rules[4].replace(b", DFS", b"")],
                      self.rules[:4] + self.rules[3:]]:
            with self.assertRaises(RuntimeError):
                lab.dfs_reference(rules)

    def test_read_only_offered_ht20(self):
        with patch.object(lab, "vendor", side_effect=[struct.pack("<I", 7),
                subprocess.CalledProcessError(1, []), struct.pack("<I", 47)]) as vendor:
            sample = lab.dfs_flags((0x1001, 0xd024, 0xd034, 0xd064, 0xd866, 0xe06a))
            self.assertEqual(sample, {36: 7, 52: None, 100: 47})
            self.assertEqual(vendor.call_args_list, [call(lab.vht80.request("per_chan_info", v))
                                                    for v in (0xd024, 0xd034, 0xd064)])
            for request in vendor.call_args_list:
                self.assertEqual(struct.unpack_from("<5I", request.args[0]), (262, 32, 20, 0, 0))
            with self.assertRaises(RuntimeError):
                lab.dfs_flags((0xd095,))
            self.assertEqual(vendor.call_count, 3)

    def test_masks_and_unknowns(self):
        sample = {c: 47 if c in self.radar else 7 for c in lab.vht80.FR_5G20}
        self.assertIn("flags_consistent", lab.dfs_summary(sample, self.radar))
        sample.update({36: 15, 52: 7, 56: 15, 60: 63, 64: 111, 100: None, 104: 0, 108: 175})
        del sample[112]
        text = lab.dfs_summary(sample, self.radar)
        for token in ("extra_radar=36", "missing_radar=52,104", "not_passive=52,56,104",
                      "inactive=60", "restricted=64", "unread=100", "invalid=104",
                      "other_bits=108", "absent=112", "review"):
            self.assertIn(token, text)
        self.assertNotIn("flags_consistent", text)

    def test_apple_reference_is_inventory_not_active_state(self):
        text = lab.apple_dfs((0xd064, 0xd866, 0xe06a, 0xe16a, 0xe26a, 0xe36a), self.radar)
        self.assertIn("apple_dfs20,40,80=1/15,1/14,4/12", text)
        self.assertIn("apple_100_80_in_table=yes", text)
        self.assertIn("apple_100_80_in_table=no", lab.apple_dfs((0xd866, 0xe16a), self.radar))

    def test_five_separate_trials(self):
        base = (0xd064,)
        with patch.object(lab, "global_fr", return_value=self.rules), \
                patch.object(lab, "country", return_value=lab.FR0), patch.object(lab, "isolated"), \
                patch.object(lab, "dfs_flags", return_value={100: 47}), \
                patch.object(lab, "compare", return_value=(base, {100: 47})) as compare, \
                contextlib.redirect_stdout(io.StringIO()) as out:
            lab.dfs_matrix(base, self.radar)
            self.assertEqual(compare.call_args_list, [call(base, r, dfs=True)
                                                      for r in (2, 5, 258, 514, 770)])
            self.assertEqual(out.getvalue().count("FR/0=restored"), 5)
            self.assertIn("review", out.getvalue())

    def test_timeout_during_dfs_still_restores(self):
        base = (0xd064,)
        with patch.object(lab, "global_fr"), patch.object(lab, "isolated"), \
                patch.object(lab, "country", return_value=lab.FR0), \
                patch.object(lab, "inventory", return_value=base) as inventory, \
                patch.object(lab, "set_fr") as change, \
                patch.object(lab, "dfs_flags", side_effect=subprocess.TimeoutExpired("iw", 6)):
            with self.assertRaises(subprocess.TimeoutExpired):
                lab.compare(base, 258, dfs=True)
            self.assertEqual(change.call_args_list, [call(lab.PROFILES[258]), call(lab.FR0)])
            inventory.assert_called_with(lab.FR0)


class CommandDiagnostics(unittest.TestCase):
    def test_vendor_error_names_operation_without_disclosing_arguments(self):
        for cmd, payload, expected in [(262, b"txpwr_target_max\0", "GET txpwr_target_max"),
                                       (263, b"chanspec\0PRIVATE", "SET chanspec"),
                                       (262, b"PRIVATE", "iw vendor")]:
            error = subprocess.CalledProcessError(204, ["iw", "PRIVATE"], stderr=b"PRIVATE (-52)\n")
            with patch.object(lab, "run", side_effect=error), self.assertRaises(type(error)):
                lab.dcmd(cmd, payload, cmd == 263)
            self.assertEqual(lab.failure(error), expected + " status=204 error=-52")
        self.assertEqual(lab.failure(subprocess.TimeoutExpired(["nmcli", "PRIVATE"], 5)),
                         "nmcli timeout")


class OfflineTargets(unittest.TestCase):
    base = (0xd064, 0xd068, 0xd06c, 0xd070, 0xd866)
    trial = base + (0xe06a,)

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        for name in ("global_fr", "isolated", "set_fr", "country", "current_spec",
                     "dcmd", "inventory", "vendor"):
            setattr(self, name, stack.enter_context(patch.object(lab, name)))
        stack.enter_context(patch.object(lab.time, "sleep"))
        self.global_fr.return_value = DfsComparison.rules
        self.current = lab.FR0
        self.spec = 0xd866
        self.set_fr.side_effect = lambda value: setattr(self, "current", value)
        self.country.side_effect = lambda: self.current
        self.inventory.side_effect = lambda value: self.base if value == lab.FR0 else self.trial
        self.current_spec.side_effect = lambda: self.spec
        self.dcmd.side_effect = self.channel_write
        self.vendor.side_effect = self.read

    def channel_write(self, cmd, payload, write):
        self.assertEqual((cmd, write), (263, True))
        self.assertEqual(payload[:9], b"chanspec\0")
        self.spec, = struct.unpack("<I", payload[9:])
        self.assertIn(self.spec, self.base if self.current == lab.FR0 else self.trial)

    def read(self, data):
        self.assertEqual(struct.unpack_from("<5I", data), (262, len(data) - 20, 20, 0, 0))
        if data[20:].startswith(b"per_chan_info\0"):
            return struct.pack("<I", 47)
        self.assertTrue(data[20:].startswith(b"txpwr_target_max\0"))
        return struct.pack("<iH4bB", 1, self.spec, 53, 54, 55, 0, 3)

    def test_six_profiles_same_primary_verified_restoration(self):
        lab.target_matrix(self.base, DfsComparison.radar)
        self.assertEqual(self.set_fr.call_args_list, [call(lab.PROFILES[r])
                         for rev in (2, 5, 258, 514, 770) for r in (rev, 0)])
        self.assertEqual(self.dcmd.call_count, 10)
        self.assertEqual((self.current, self.spec), (lab.FR0, 0xd866))
        self.assertEqual(self.out.getvalue().count("target_dBm="), 11)
        self.assertEqual(self.out.getvalue().count("FR/0=restored"), 5)
        self.assertIn("5/5 revisions=2,5,258,514,770", self.out.getvalue())

    def test_refused_baseline_target_identified_without_trial(self):
        def refused(data):
            if data[20:].startswith(b"txpwr_target_max\0"):
                error = subprocess.CalledProcessError(204, ["iw"], stderr=b"PRIVATE (-52)")
                error.operation = "GET txpwr_target_max"
                raise error
            return self.read(data)
        self.vendor.side_effect = refused
        with self.assertRaisesRegex(RuntimeError, "No reliable offline"):
            lab.target_matrix(self.base, DfsComparison.radar)
        self.set_fr.assert_not_called()
        self.assertIn("GET txpwr_target_max status=204 error=-52", self.out.getvalue())
        self.assertIn("0/5 revisions=-", self.out.getvalue())
        self.assertNotIn("PRIVATE", self.out.getvalue())

    def test_partial_candidate_does_not_count_or_prevent_other_safe_reads(self):
        def partial(data):
            if (self.current == lab.PROFILES[5] and self.spec == 0xe06a
                    and data[20:].startswith(b"txpwr_target_max\0")):
                return struct.pack("<iH4bB", 0, self.spec, 50, -128, 50, 0, 3)
            return self.read(data)
        self.vendor.side_effect = partial
        with self.assertRaisesRegex(RuntimeError, "Incomplete target comparison"):
            lab.target_matrix(self.base, DfsComparison.radar)
        self.assertIn("4/5 revisions=2,258,514,770", self.out.getvalue())
        self.assertEqual(self.out.getvalue().count("FR/0=restored"), 5)
        self.assertEqual((self.current, self.spec), (lab.FR0, 0xd866))

    def test_no_write_when_block_or_flags_missing(self):
        self.vendor.side_effect = lambda _: struct.pack("<I", 7)
        with self.assertRaisesRegex(RuntimeError, "DFS flags"):
            lab.target_pair(self.trial, lab.PROFILES[2])
        self.isolated.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            lab.offline_channel(0xe06a, self.trial, lab.PROFILES[2])
        self.dcmd.assert_not_called()

    def test_never_invent_missing_eighty(self):
        with self.assertRaisesRegex(RuntimeError, "width not offered"):
            lab.target_pair(self.base, lab.PROFILES[2])
        with self.assertRaisesRegex(RuntimeError, "Unlisted"):
            lab.offline_channel(0xe06a, self.base, lab.FR0)
        self.dcmd.assert_not_called()

    def test_unreliable_reference_stops_before_revision_write(self):
        def stale(data):
            if data[20:].startswith(b"txpwr_target_max\0"):
                return struct.pack("<iH4bB", 1, 0xd064, 53, 54, 55, 0, 3)
            return self.read(data)
        self.vendor.side_effect = stale
        with self.assertRaisesRegex(RuntimeError, "No reliable offline"):
            lab.target_matrix(self.base, DfsComparison.radar)
        self.set_fr.assert_not_called()
        self.assertNotIn("target_dBm=", self.out.getvalue())

    def test_timeout_after_wide_selection_restores_both(self):
        def timeout(data):
            if self.spec == 0xe06a:
                raise subprocess.TimeoutExpired("iw", 6)
            return self.read(data)
        self.vendor.side_effect = timeout
        with self.assertRaises(subprocess.TimeoutExpired):
            lab.target_matrix(self.base, DfsComparison.radar)
        self.assertEqual((self.current, self.spec), (lab.FR0, 0xd866))
        self.assertEqual(self.set_fr.call_count, 2)

    def test_failure_to_restore_offline_channel_is_fatal(self):
        self.spec = 0xd064
        def fail_restore(cmd, payload, write):
            if payload.endswith(struct.pack("<I", 0xd064)):
                raise OSError()
            self.channel_write(cmd, payload, write)
        self.dcmd.side_effect = fail_restore
        with self.assertRaises(lab.RestoreError):
            lab.target_matrix(self.base, DfsComparison.radar)
        self.set_fr.assert_not_called()

    def test_connected_reference_keeps_no_identifiers(self):
        link = b"Connected to PRIVATE\n SSID: PRIVATE\n signal: -55 dBm\n tx bitrate: 300.0 MBit/s PRIVATE\n"
        with patch.object(lab, "run", return_value=link):
            lab.reference_snapshot("Connected before")
        self.assertIn("signal: -55 dBm tx bitrate: 300.0 MBit/s", self.out.getvalue())
        self.assertNotIn("PRIVATE", self.out.getvalue())

    def test_disconnected_snapshot_only_queries(self):
        with patch.object(lab, "run") as run:
            lab.reference_snapshot("Disconnected", connected=False)
        run.assert_not_called()
        self.dcmd.assert_not_called()
        self.set_fr.assert_not_called()
        self.assertIn("Disconnected FR/0 chanspec=0xd866", self.out.getvalue())
