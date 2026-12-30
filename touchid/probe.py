#!/usr/bin/env python3
"""Read sysfs only. No USB requests, account names, addresses or FDR contents."""
import json
from pathlib import Path


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def configurations(raw):
    configs = {}
    current = interface = None
    while raw:
        if len(raw) < 2 or not 2 <= raw[0] <= len(raw):
            raise ValueError('invalid descriptor length')
        desc, raw = raw[:raw[0]], raw[raw[0]:]
        kind = desc[1]
        if kind == 2:
            if len(desc) < 9 or desc[5] in configs:
                raise ValueError('invalid configuration')
            current = {}
            configs[desc[5]] = (desc[4], current)
            interface = None
        elif kind == 4:
            if len(desc) < 9 or current is None or tuple(desc[2:4]) in current:
                raise ValueError('invalid interface')
            interface = set()
            current[tuple(desc[2:4])] = (desc[5:8].hex(), desc[4], interface)
        elif kind == 5:
            if len(desc) < 7 or interface is None:
                raise ValueError('invalid endpoint')
            if desc[3] & 3 == 2:
                interface.add(desc[2])
    return configs


def candidates(raw):
    # Mirror the display, CDC-NCM and SEP descriptor checks of t1_cfgsel.
    expected = {(3, 0): ('100000', 2, {0x85, 2}), (4, 0): ('020d00', 0, set()),
                (5, 1): ('0a0001', 2, {0x86, 4}), (7, 0): ('fff911', 2, {0x88, 5})}
    return [n for n, (count, interfaces) in configurations(raw).items()
            if count == 8 and len({key[0] for key in interfaces}) == 8
            and all(interfaces.get(k) == v for k, v in expected.items())]


def efi_status():
    # A missing mount or a permission error must never mean missing machine data.
    try:
        mounts = Path('/proc/self/mountinfo').read_text().splitlines()
        if not any(row.split()[4] == '/boot' and ' - vfat ' in row for row in mounts):
            return 'unknown'
        Path('/boot/EFI/APPLE/EMBEDDEDOS/FDRData').stat()
        return 'path-present-unvalidated'
    except FileNotFoundError:
        return 'path-not-found-on-boot'
    except OSError:
        return 'unknown'


def snapshot():
    devices = []
    for usb in Path('/sys/bus/usb/devices').glob('*'):
        if (read(usb/'idVendor'), read(usb/'idProduct')) != ('05ac', '8600'):
            continue
        try:
            matches = candidates((usb/'descriptors').read_bytes())
        except (ValueError, OSError):
            matches = None
        drivers = {}
        for iface in usb.glob('*:*'):
            if (iface/'bInterfaceNumber').exists():
                driver = (iface/'driver').resolve().name
                drivers[read(iface/'bInterfaceNumber') or '?'] = driver if driver in (
                    'uvcvideo', 'usbhid', 'apple_t1_ncm', 'apple-t1-ncm', 'appletbdrm',
                    'cdc_ncm') else 'other-or-unbound'
        devices.append(dict(active=read(usb/'bConfigurationValue'), candidates=matches,
                            interfaces=drivers, wakeup=read(usb/'power/wakeup'),
                            runtime=read(usb/'power/runtime_status')))
    return dict(reference=read(Path('/sys/class/dmi/id/product_name')) == 'MacBookPro14,3',
                usb=devices, fdr=efi_status(), sleep=read(Path('/sys/power/mem_sleep')),
                loaded={m: Path('/sys/module', m).exists() for m in
                        ('apple_ibridge','apple_touchbar','t1_cfgsel','apple_t1_ncm','appletbdrm')})


if __name__ == '__main__':
    print(json.dumps(snapshot(), indent=2))
