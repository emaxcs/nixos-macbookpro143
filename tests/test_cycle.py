import json
import unittest
from qualification.cycle import events


class CycleTest(unittest.TestCase):
    def test_isolation_timing_privacy(self):
        rows = [dict(__MONOTONIC_TIMESTAMP=str(n * 1000), MESSAGE=m) for n, m in enumerate([
            'Oops: previous', 'PM: suspend entry (deep)', 'ACPI: PM: Low-level resume complete',
            'WARNING: secret', 'PM: suspend exit', 'brcmf_msgbuf_query_dcmd: Timeout on response',
            'PM: suspend entry (s2idle)', 'PM: suspend exit'])]
        result = events(rows, 1)
        self.assertEqual(result['counts']['oops'], 0)
        self.assertEqual(result['counts']['warnings'], 1)
        self.assertEqual(result['wake_to_exit_ms'], [2, None])
        self.assertEqual([c['wifi_timeouts'] for c in result['cycles']], [1, 0])
        self.assertNotIn('secret', json.dumps(result))

    def test_no_cycle(self):
        self.assertEqual(events([], 0)['cycles'], [])
