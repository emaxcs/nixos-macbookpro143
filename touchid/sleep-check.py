#!/usr/bin/env python3
"""Compare two passive snapshots across ONE independently authorised S3 trial."""
import argparse
import json
from pathlib import Path
import subprocess
import time

from probe import snapshot, read


def number(path):
    value = read(Path(path))
    return int(value) if value and value.isdecimal() else None


def collect():
    data = snapshot()
    data.update(boot=time.clock_gettime(time.CLOCK_BOOTTIME), mono=time.monotonic(),
                power=number('/sys/class/power_supply/ADP1/online'),
                energy=number('/sys/class/power_supply/BAT0/energy_now'),
                success=number('/sys/power/suspend_stats/success'),
                ncm=Path('/sys/class/net/t1ncm0').exists())
    data['units'] = {}
    for unit in ('t1-touchid-auth', 't1-touchbar-hw', 't1-xart-storage@t1ncm0', 'fprintd'):
        state = subprocess.run(['systemctl', 'is-active', unit+'.service'], capture_output=True,
                               text=True, timeout=5).stdout.strip()
        data['units'][unit] = state if state in {'active', 'failed', 'inactive'} else 'unknown'
    return data


def compare(before, after):
    delta = after['boot'] - before['boot'] - (after['mono'] - before['mono'])
    if after['mono'] <= before['mono'] or delta < -0.01:
        raise ValueError('incompatible snapshots')
    result = {'estimated_sleep_seconds': round(max(0.0, delta), 2), 'before': before, 'after': after}
    if None not in (before['success'], after['success']):
        result['successful_suspend_delta'] = after['success'] - before['success']
    if (before['power'] == after['power'] == 0 and None not in (before['energy'], after['energy'])
            and before['energy'] >= after['energy'] and delta >= 1800):
        result['interval_average_watts'] = round((before['energy'] - after['energy']) *
                                                0.0036 / (after['boot'] - before['boot']), 3)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('phase', choices=['before', 'after'])
    cli.add_argument('file', type=Path)
    args = cli.parse_args()
    if args.phase == 'before':
        import os
        with os.fdopen(os.open(args.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
            json.dump(collect(), stream)
    else:
        print(json.dumps(compare(json.loads(args.file.read_text()), collect()), indent=2))
