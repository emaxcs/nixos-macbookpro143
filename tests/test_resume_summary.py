import unittest

from scripts.resume_summary import cycles


class ResumeSummary(unittest.TestCase):
    def test_xhci_reinit_is_not_removal(self):
        first, second = cycles(["PM: suspend entry (deep)"] + [
            f"xhci_hcd 0000:{bus}:00.0: xHC error in resume, USBSTS 0x401, Reinit"
            for bus in ("07", "07", "7d", "00")
        ] + ["PM: suspend exit", "PM: suspend entry (deep)"])
        self.assertEqual(first["external_xhci_reinitialized"], 2)
        self.assertEqual(first["external_xhci_removed"], 0)
        self.assertEqual(second["external_xhci_reinitialized"], 0)

    def test_sxfp_counts_only_driver_messages_in_window(self):
        first, second = cycles([
            "thunderbolt 0000:06:00.0: SXFP skipped: no ordered integrated xHCI",
            "PM: suspend entry (deep)",
            "thunderbolt 0000:06:00.0: SXFP completed",
            "thunderbolt 0000:7c:00.0: SXFP failed: private-value",
            "PM: suspend exit",
            "PM: suspend entry (deep)",
            "thunderbolt 0000:06:00.0: SXFP skipped: CS_20 check failed",
            "other: SXFP completed",
        ])
        self.assertEqual(first["sxfp_completed"], 1)
        self.assertEqual(first["sxfp_failed"], 1)
        self.assertEqual(first["sxfp_skipped"], 0)
        self.assertEqual(second["sxfp_skipped"], 1)
        self.assertEqual(second["sxfp_completed"], 0)
        self.assertNotIn("private-value", str(first))

    def test_thunderbolt_shutdowns_and_input_suspend(self):
        first, second = cycles([
            "tb_cfg_read: -108",
            "PM: suspend entry (deep)",
            "apple-touchbar tb: Touchbar suspended.",
            "usb 1-3: reset high-speed USB device number 2 using xhci_hcd",
            "thunderbolt 0000:06:00.0: not ready 1023ms after resume; giving up",
            "kernel: tb_cfg_read: -108\n",
            "WARNING: CPU: 3 PID: 3156 at drivers/thunderbolt/ctl.c:1130 tb_cfg_read+0xa1",
            "RIP: 0010:tb_cfg_read+0xa1/0xf0 [thunderbolt]",
            "tb_cfg_write: -108",
            "tb_cfg_write: -1080",
            "tb_cfg_read: -110",
            "xhci_hcd 0000:07:00.0: disabling already-disabled device",
            "PM: suspend exit",
            "PM: suspend entry (deep)",
            "other 0000:07:00.0: disabling already-disabled device",
            "xhci_hcd 0000:07:00.0: not ready 65535ms after resume; giving up",
            "usb 1-30: reset high-speed USB device number 3 using xhci_hcd",
        ])
        for key in ("thunderbolt_read_shutdowns", "thunderbolt_write_shutdowns",
                    "xhci_double_disables", "thunderbolt_resume_giveups"):
            self.assertEqual((first[key], second[key]), (1, 0))
        self.assertTrue(first["touchbar_suspend_seen"])
        self.assertTrue(first["usb_1_3_reset_seen"])
        self.assertFalse(second["usb_1_3_reset_seen"])
        self.assertFalse(first["touchbar_resume_seen"])
        self.assertFalse(second["touchbar_suspend_seen"])
        self.assertFalse(first["oops"])

    def test_windows_and_privacy(self):
        rows = list(cycles([
            "brcmf_msgbuf_query_dcmd: Timeout",
            "PM: suspend entry (deep)",
            "apple-touchbar tb: Touchbar resumed.",
            "brcmf_c_preinit_dcmds: Firmware: BCM43602 private-value",
            "PM: suspend exit",
            "PM: suspend entry (s2idle)",
            "PM: suspend exit",
            "brcmf_msgbuf_query_dcmd: Timeout",
            "Oops: private-value",
        ]))
        self.assertEqual([r["wifi_timeouts"] for r in rows], [0, 1])
        self.assertTrue(rows[0]["wifi_firmware_seen"])
        self.assertTrue(rows[0]["touchbar_resume_seen"])
        self.assertFalse(rows[1]["touchbar_resume_seen"])
        self.assertTrue(rows[1]["oops"])
        self.assertNotIn("private-value", str(rows))

    def test_incomplete_and_duplicate_removals(self):
        row, = cycles(["PM: suspend entry (deep)",
                       "Unable to change power state from D3cold to D0"] +
                      [f"xhci_hcd 0000:{bus}:00.0: remove, state 4"
                       for bus in ("07", "07", "7d", "00")])
        self.assertEqual(row["external_xhci_removed"], 2)
        self.assertEqual(row["pci_d3cold_errors"], 1)
        self.assertFalse(row["exited"])

    def test_no_entry(self):
        self.assertEqual(list(cycles(["PM: suspend exit"])), [])
