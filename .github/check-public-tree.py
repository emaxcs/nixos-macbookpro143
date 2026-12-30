#!/usr/bin/env python3
"""Check tracked files before publication. Never print matched values."""
from pathlib import Path
import re
import subprocess
import sys

BLOCKED = {'.bin', '.fw', '.ko', '.ucode', '.nvram', '.log', '.trace', '.bundle', '.pcap', '.pcapng', '.memboot',
           '.p12', '.pfx', '.raw', '.pem', '.key', '.dsl', '.aml', '.zip', '.bak', '.rej'}
HOST = {'configuration.nix', 'hardware-configuration.nix', 'mbp143.nix'}
# Only null, broadcast and the three fixed test addresses are allowed.
SAMPLES = {bytes.fromhex(v) for v in ('000000000000', 'ffffffffffff', '001122334455',
                                     '020000000001', '00904c000000')}
RULES = {
    'hardware serial': rb'(?im)\b(?:serial(?: number)?|product_serial|board_serial|product_uuid|chassis_serial)\s*[:=]\s*["\x27]?[a-z0-9-]{6,}',
    'wireless identity': rb'(?i)\b(?:live|free|bbox|orange|sfr)[-_ ]?(?:box)?[-_][0-9a-f]{4,}\b',
    'wireless configuration': rb'(?im)^\s*(?:ssid|bssid|psk|macaddr|boardrev|sromrev)\s*=\s*\S',
    'local path': rb'/(?:home|Users)/[\w.-]+/|/(?:var/)?tmp/mbp[\w.-]*\d{6,}',
    'host identity': rb'(?im)\b(?:machine-id|machine_id|partuuid|disk_uuid)\s*[:=]\s*["\x27]?[0-9a-f-]{32,36}\b',
    'private key': rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----',
    'access token': rb'\b(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{40,})',
}


def problems(path, data):
    if (path.suffix in BLOCKED or path.name.startswith(('.env', 'brcmfmac43602-pcie'))
            or path.name in {'wifi-nvram.txt', 'keybag.state'}
            or {'private', 'FDRData', 'catacombs', 'xart', 'machine-data'}.intersection(path.parts)
            or (path.name in HOST and path.parent.as_posix() not in
                {'tests/fixtures/official-install', 'templates/official-install', 'examples'})):
        yield 'private file type'
    for match in re.findall(rb'(?i)\b(?:[a-f0-9]{2}[:-]){5}[a-f0-9]{2}\b', data):
        if bytes.fromhex(re.sub(rb'[:-]', b'', match).decode()) not in SAMPLES:
            yield 'hardware address'
            break
    for reason, pattern in RULES.items():
        if reason == 'wireless configuration' and path == Path('tests/fixtures/synthetic-nvram.txt'):
            continue
        if re.search(pattern, data):
            yield reason


def main():
    files = subprocess.check_output(['git', 'ls-files', '-z']).split(b'\0')[:-1]
    failed = False
    for index, name in enumerate(files, 1):
        path = Path(name.decode())
        if path.is_symlink() or not path.is_file():
            print('Unexpected file or symlink in tracked sources', file=sys.stderr)
            failed = True
            continue
        for reason in problems(path, path.read_bytes()):
            print(f'Publication blocked: {reason} in tracked file #{index}', file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
