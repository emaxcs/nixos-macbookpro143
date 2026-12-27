#!/usr/bin/env python3
"""Read two local snapshots around one manually supervised sleep. Never suspend."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from resume_summary import cycles


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def command(*args):
    try:
        proc = subprocess.run(args, timeout=6, capture_output=True, text=True)
        return proc.stdout if not proc.returncode else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def interrupts(dev):
    rows = read('/proc/interrupts') or ''
    irqs = {p.name for p in (dev / 'msi_irqs').glob('*')} or {read(dev / 'irq')}
    counts = [sum(map(int, match[2].split())) for match in
              re.finditer(r'^ *([0-9]+):((?: +[0-9]+)+)', rows, re.M) if match[1] in irqs]
    return sum(counts) if counts else None


def pci(dev):
    fields = ['power_state', 'power/runtime_status', 'power/control', 'd3cold_allowed',
              'current_link_width', 'current_link_speed', 'link/l1_aspm']
    return {**{f: read(dev / f) for f in fields}, 'interrupts': interrupts(dev),
            'bound': (dev / 'driver').exists()}


def radio_metrics(link):
    """Keep only numeric values, never the network or access point identity."""
    def value(pattern):
        match = re.search(pattern, link or '', re.MULTILINE)
        return float(match[1]) if match else None

    return dict(frequency_mhz=value(r'^\s*freq:\s*(\d+(?:\.\d+)?)\s*(?:MHz)?\s*$'),
                signal_dbm=value(r'^\s*signal:\s*(-?\d+(?:\.\d+)?)\s+dBm\s*$'))


def wifi(dev, ping):
    result = dict(pci(dev), driver_ok=(dev / 'driver').resolve().name == 'brcmfmac',
                  upstream=pci(dev.resolve().parent), interface=False)
    for iface in (dev / 'net').glob('*'):
        routes = command('ip', '-j', '-4', 'route', 'show', 'default', 'dev', iface.name)
        gateway = next((r['gateway'] for r in json.loads(routes or '[]') if 'gateway' in r), None)
        result.update(radio_metrics(command('iw', 'dev', iface.name, 'link')))
        result.update(interface=True, carrier=read(iface / 'carrier'),
                      operstate=read(iface / 'operstate'), route=bool(gateway) if routes else None,
                      gateway_reply=(command('ping', '-n', '-I', iface.name, '-c1', '-W2', gateway)
                                     is not None) if ping and gateway else None)
        break
    return result


def snapshot(ping):
    devices = sorted(Path('/sys/bus/pci/devices').glob('*'))
    def select(vendor, device):
        return [d for d in devices if read(d / 'vendor') == vendor and read(d / 'device') == device]

    codecs = [read(f) for f in Path('/proc/asound').glob('card*/codec*')]
    return dict(
        ac_online=[read(d / 'online') for d in Path('/sys/class/power_supply').glob('*')
                   if read(d / 'type') == 'Mains'],
        sleep=read('/sys/power/mem_sleep'), aspm=read('/sys/module/pcie_aspm/parameters/policy'),
        wifi=[wifi(d, ping) for d in select('0x14e4', '0x43ba')],
        thunderbolt=[pci(d) for d in select('0x8086', '0x15d2')],
        xhci=[pci(d) for d in devices if read(d / 'class') == '0x0c0330'],
        ibridge=any(read(d / 'idVendor') == '05ac' and read(d / 'idProduct') == '8600'
                    for d in Path('/sys/bus/usb/devices').glob('*')),
        hid_bound=sum((d / 'driver').exists() for d in Path('/sys/bus/hid/devices').glob('*:05AC:8600.*')),
        touchbar_bound=len(list(Path('/sys/bus/hid/drivers/apple-touchbar').glob('*:*'))),
        guard=read('/sys/module/apple_ibridge/parameters/skip_acpi_power'),
        cs8409=any('CS8409' in (v or '') for v in codecs) if any(codecs) else None,
        pipewire_sink=command('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@') is not None,
        pipewire_source=command('wpctl', 'get-volume', '@DEFAULT_AUDIO_SOURCE@') is not None,
        modules={m: Path('/sys/module', m).exists() for m in
                 ('apple_ibridge', 'apple_touchbar', 'snd_hda_codec_cs8409',
                  'brcmfmac', 'thunderbolt', 'acpi_call')})


def events(records, start):
    rows = [(int(r['__MONOTONIC_TIMESTAMP']), r['MESSAGE']) for r in records
            if isinstance(r.get('MESSAGE'), str) and int(r['__MONOTONIC_TIMESTAMP']) >= start]
    messages = [m for _, m in rows]
    report = list(cycles(messages))
    wake = None
    durations = []
    for stamp, message in rows:
        if 'PM: suspend entry' in message:
            wake = None
        if 'ACPI: PM: Low-level resume complete' in message:
            wake = stamp
        if 'PM: suspend exit' in message:
            durations.append((stamp - wake) / 1000 if wake is not None else None)
            wake = None
    patterns = dict(warnings=r'WARNING:|WARN_ON', oops=r'Oops:|kernel BUG at',
                    d3_timeout='Timeout on response for entering D3',
                    probe_failed='probe after resume failed', timeouts='timed? ?out',
                    wifi_queries='brcmf_msgbuf_query_dcmd: Timeout',
                    pci_errors=r'PCIe Bus Error|AER:|D3cold to D0',
                    gpio_loss='cs_8409_apple_lost_state', usb_reset=r'reset .* USB device')
    return dict(cycles=report, wake_to_exit_ms=durations, journal_records=len(rows),
                counts={k: sum(bool(re.search(p, m, re.I)) for m in messages)
                        for k, p in patterns.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['before', 'after'])
    parser.add_argument('state', type=Path)
    parser.add_argument('--gateway', action='store_true', help='one ICMP probe via the Wi-Fi gateway')
    args = parser.parse_args()
    boot = read('/proc/sys/kernel/random/boot_id')
    if not boot:
        parser.error('Boot identity unavailable')
    if args.phase == 'before':
        data = snapshot(args.gateway)
        with args.state.open('x') as out:
            args.state.chmod(0o600)
            json.dump(dict(boot=boot, start=time.monotonic_ns() // 1000,
                           gateway=args.gateway, before=data), out)
        print(json.dumps(data, indent=2))
        return
    saved = json.loads(args.state.read_text())
    if boot != saved['boot'] or saved['gateway'] != args.gateway:
        parser.error('Use the same boot and --gateway setting')
    after = snapshot(args.gateway)
    log = command('journalctl', '-q', '-k', '-b', '-o', 'json', '--output-fields=MESSAGE', '--no-pager')
    summary = events(map(json.loads, log.splitlines()), saved['start']) if log else None
    unit = command('journalctl', '-q', '-b', '-u', 'systemd-suspend.service', '-o', 'json', '--no-pager')
    calls = None
    if unit:
        calls = [r.get('MESSAGE') for r in map(json.loads, unit.splitlines())
                 if int(r['__MONOTONIC_TIMESTAMP']) >= saved['start']]
    print(json.dumps(dict(before=saved['before'], after=after, kernel=summary,
                          socw={p: calls.count(f'mbp143-socw: {p} completed') for p in ('pre', 'post')}
                          if calls is not None else None), indent=2))


if __name__ == '__main__':
    main()
