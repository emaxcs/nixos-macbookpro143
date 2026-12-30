"""Exercise the controls without reaching tracefs or issuing a sleep request."""
import os
from pathlib import Path
import subprocess
import unittest

SCRIPT = (Path(__file__).parents[1] / 'qualification/wake-s3.sh').read_text()


class PowerCapture(unittest.TestCase):
    def test_power_status_never_reaches_suspend(self):
        stub = """cat() {
          case "$1" in
            */ADP1/online) echo 0;;
            */BAT0/status) echo Discharging;;
            *) return 1;;
          esac
        }
        """
        code = SCRIPT.split('lid_test=false')[0] + 'exit 9'
        result = subprocess.run(['bash', '-c', stub + code, 'trial', '--power-status'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, 'ADP1=0 BAT0=Discharging\n')

    def test_lid_control_rejects_gen11(self):
        start = SCRIPT.index('if $lid_control; then')
        guard = SCRIPT[start:SCRIPT.index('check_wifi_history()', start)]
        for hook, expected in [('mbp143-lid-wake pre suspend', 1),
                               ('mbp143-t1-socw pre suspend', 0)]:
            code = 'lid_control=true; die() { exit 1; }; systemctl() { echo "$HOOK"; }; ' + guard
            result = subprocess.run(['bash', '-c', code], env=dict(os.environ, HOOK=hook))
            self.assertEqual(result.returncode, expected)

    def test_wifi_history(self):
        guard = SCRIPT[SCRIPT.index('check_wifi_history()'):SCRIPT.index('exec 8>')]
        for line, expected in [('PM: suspend exit', 0),
                               ('brcmf_msgbuf_query_dcmd: Timeout on response', 1),
                               ('brcmf_pcie_pm_enter_D3: Timeout on response', 1),
                               ('unreadable', 1)]:
            code = ('set -o pipefail; die() { exit 1; }; '
                    'journalctl() { echo "$LINE"; [[ $LINE != unreadable ]]; }; ' + guard)
            result = subprocess.run(['bash', '-c', code], env=dict(os.environ, LINE=line))
            self.assertEqual(result.returncode, expected)

    def test_function_filter_required_before_tracing(self):
        import tempfile
        block = SCRIPT[SCRIPT.index('enable_power_trace()'):SCRIPT.index('echo 1 > "$trace/tracing_on"')]
        with tempfile.TemporaryDirectory() as root:
            code = 'set -eu; die() { exit 1; }; power_trace=true; trace=$1; out=$1; ' + block
            args = ['bash', '-c', code, 'trial', root]
            self.assertNotEqual(subprocess.run(args).returncode, 0)
            tracer = Path(root) / 'current_tracer'
            self.assertFalse(tracer.exists())
            (Path(root) / 'set_ftrace_filter').touch()
            subprocess.run(args, check=True)
            self.assertEqual(tracer.read_text().strip(), 'function')
            names = (Path(root) / 'functions').read_text().splitlines()
            self.assertIn('acpi_ac_notify', names)
            self.assertIn('brcmf_pcie_probe', names)
            self.assertTrue(all(name.isidentifier() for name in names))
