import unittest

from qualification.wifi import summarize


class WifiJournal(unittest.TestCase):
    def test_resume_and_privacy(self):
        a, b = [":".join([x] * 6) for x in ("12", "34")]
        boot, wake, again = summarize([
            "[ 5.0] kernel: PM: suspend entry (deep)",
            "[ 6.0] kernel: PM: suspend exit",
            "[ 8.1] brcmf_p2p_send_action_frame: Unknown Frame: category 0xa, action 0x8",
            "[ 61.0] kernel: PM: suspend exit",
            "[ 62.0] brcmf_msgbuf_query_dcmd: Timeout on response",
            f"[ 1.0] CTRL-EVENT-CONNECTED - Connection to {a} completed",
            "[ 4.0] CTRL-EVENT-DISCONNECTED reason=3 locally_generated=1",
            f"[ 7.0] CTRL-EVENT-CONNECTED - Connection to {b} completed",
            "[ 8.0] WNM: Disassociation Imminent secret",
            "[ 9.0] CTRL-EVENT-DISCONNECTED reason=3 locally_generated=1",
            "[ 10.0] CTRL-EVENT-ASSOC-REJECT status_code=16",
            f"[ 53.0] CTRL-EVENT-CONNECTED - Connection to {b} completed",
            f"[ 63.0] CTRL-EVENT-CONNECTED - Connection to {b} completed",
        ])
        self.assertEqual(boot["disconnects"], 1)
        self.assertEqual(wake["first_connection_s"], 1)
        self.assertEqual(again["first_connection_s"], 2)
        self.assertTrue(wake["changed_bss"])
        self.assertFalse(again["changed_bss"])
        self.assertEqual(wake["reconnect_s"], [44])
        for key in ("disconnects", "local_reason3", "assoc_status16", "wnm_imminent", "tx_btm_refused"):
            self.assertEqual(wake[key], 1)
        self.assertEqual(wake["query_timeouts"], 0)
        self.assertEqual(again["query_timeouts"], 1)
        for token in (a, b, "secret"):
            self.assertNotIn(token, repr([boot, wake, again]))

    def test_missing_data(self):
        with self.assertRaises(ValueError):
            summarize([])
        p, = summarize(["[ 1.0] CTRL-EVENT-DISCONNECTED reason=30 locally_generated=1"])
        self.assertTrue(p["pending_disconnect"])
        self.assertEqual(p["local_reason3"], 0)
        self.assertIsNone(p["changed_bss"])
        self.assertIsNone(p["first_connection_s"])

    def test_driver_events_before_resume_exit(self):
        boot, first, second = summarize([
            "[ 1.0] brcmfmac: mbp143-fem: already set",
            "[ 2.0] PM: suspend entry (deep)",
            "[ 3.0] brcmfmac: mbp143-fem: restored",
            "[ 4.0] brcmfmac: brcmf_c_preinit_dcmds: Firmware: BCM43602/2 private",
            "[ 5.0] PM: suspend exit",
            "[ 6.0] CTRL-EVENT-DISCONNECTED reason=12",
            "[ 7.0] PM: suspend entry (deep)",
            "[ 8.0] brcmfmac: mbp143-fem: unavailable, skipped",
            "[ 9.0] PM: suspend exit",
            "[ 10.0] CTRL-EVENT-DISCONNECTED reason=120",
        ])
        self.assertEqual(boot["fem_already_set"], 1)
        self.assertEqual(boot["firmware_loads"], 0)
        self.assertEqual(first["fem_restored"], 1)
        self.assertEqual(first["firmware_loads"], 1)
        self.assertEqual(first["transition_reason12"], 1)
        self.assertEqual(second["transition_reason12"], 0)
        self.assertEqual(second["fem_failed"], 1)
        self.assertEqual(second["fem_restored"], 0)
        self.assertNotIn("private", repr(first))
