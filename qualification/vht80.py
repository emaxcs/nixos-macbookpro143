# SPDX-License-Identifier: MIT
"""Read-only BCM43602 firmware report. No scans, identifiers or raw dumps."""
import re
import struct
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

TARGET = (100, 104, 108, 112)
# The 19 5 GHz HT20 primaries observed on the reference FR/0 firmware.
# Readers must also check membership in the current firmware inventory.
FR_5G20 = (*range(36, 65, 4), *range(100, 141, 4))
SCALARS = ("bw_cap", "vhtmode", "nmode", "mimo_bw_cap")
POWER = ("txpwr_target_max", "chanspec_txpwr_max")
BOARD = ("0x14e4", "0x43ba", "0x106b", "0x0173")


def request(name, spec=None):
    if name not in ("country", "chanspec", "chanspecs", "per_chan_info", *SCALARS, *POWER):
        raise ValueError("unsupported query")
    payload = name.encode("ascii") + b"\0"
    if name == "bw_cap":
        payload += struct.pack("<I", 1)  # WLC_BAND_5G
    if name == "per_chan_info":
        if spec not in [0xd000 | c for c in FR_5G20]:
            raise ValueError("unexpected channel")
        payload += struct.pack("<I", spec)
    size = {"chanspecs": 1536, "chanspec_txpwr_max": 1536, "txpwr_target_max": 64}.get(name, 32)
    # vendor.h: BRCMF_C_GET_VAR, length, offset, set=false, magic
    return struct.pack("<5I", 262, size, 20, 0, 0) + payload.ljust(size, b"\0")


def reply(raw, size):
    attrs = {}
    while raw:
        if len(raw) < 4:
            raise ValueError("truncated attribute")
        length, key = struct.unpack_from("<HH", raw)
        end = (length + 3) & ~3
        if length < 4 or end > len(raw) or key not in (1, 2) or key in attrs:
            raise ValueError("invalid attribute")
        attrs[key] = raw[4:length]
        raw = raw[end:]
    if attrs.get(1) != struct.pack("<H", size) or len(attrs.get(2, b"")) != size:
        raise ValueError("invalid reply length")
    return attrs[2]


def decode(spec):
    """D11AC contiguous channels, MHz width, center, primary."""
    offsets = {0x1000: (0,), 0x1800: (-2, 2), 0x2000: (-6, -2, 2, 6)}
    side = (spec >> 8) & 7
    delta = offsets.get(spec & 0x3800, ())
    band = spec >> 14
    if band not in (0, 3) or side >= len(delta):
        return None
    center = spec & 255
    primary = center + delta[side]
    if band == 0 and (len(delta) > 2 or not 1 <= primary <= 14):
        return None
    if band == 3 and not 15 <= primary < 255:
        return None
    return 20 * len(delta), center, primary


def channel_inventory(values):
    """Preserve both 2.4 GHz HT40 sidebands even for a shared primary."""
    inventory = {}
    for spec in values:
        decoded = decode(spec)
        if decoded is None:
            continue
        width, center, primary = decoded
        band = 5 if spec >> 14 == 3 else 2
        inventory.setdefault((band, width), set()).add((primary, center))
    return inventory


def specs(data):
    count, = struct.unpack_from("<I", data)
    if count > (len(data) - 4) // 4:
        raise ValueError("truncated list")
    return struct.unpack_from(f"<{count}I", data, 4)


def country(data):
    abbr, rev, code = struct.unpack_from("<4si4s", data)
    def clean(value):
        field = value.split(b"\0", 1)[0]
        return field.decode("ascii") if re.fullmatch(rb"[A-Z0-9]{2,3}", field) else "?"
    return f"country_abbrev={clean(abbr)} ccode={clean(code)} rev={rev}"


def report(query):
    before = query("country")[:12]
    values = specs(query("chanspecs"))
    spec, = struct.unpack_from("<I", query("chanspec"))
    if query("country")[:12] != before:
        raise ValueError("country changed during sampling")
    print(country(before))
    wide = [d for v in values if (d := decode(v)) and d[0] == 80]
    primaries = sorted({d[2] for d in wide if d[1] == 106})
    print(f"total={len(values)} raw80={len(wide)} center106={len(primaries)} primaries={primaries}")
    table = channel_inventory(values)
    for (band, width), entries in sorted(table.items()):
        # A primary can occur twice with different HT40 offsets on 2.4 GHz.
        pairs = ",".join(f"{p}@{c}" for p, c in sorted(entries))
        print(f"{band}g/{width} entries={len(entries)} primary@center={pairs}")
    print(f"unclassified_or_duplicate={len(values) - sum(map(len, table.values()))}")
    d = decode(spec)
    print(f"chanspec=0x{spec:04x}", f"width={d[0]} center={d[1]} primary={d[2]}" if d else "unsupported")
    for key, arg in [(k, None) for k in SCALARS] + [
            ("per_chan_info", v) for v in values if v in [0xd000 | c for c in TARGET]]:
        label = f"{key}[{arg & 255}]" if arg else key
        try:
            value, = struct.unpack_from("<I", query(key, arg))
            print(f"{label}={value:#x}")
        except (ValueError, subprocess.CalledProcessError):
            print(f"{label}=unavailable")


def power_table(data, offered):
    """wlioctl.h wl_chanspec_txpwr_max_t v1. Keep maxima in native units."""
    version, length, count = struct.unpack_from("<HHI", data)
    if version != 1 or not 0 < count <= (len(data) - 8) // 4 or length != 8 + count * 4:
        raise ValueError("unrecognized power table")
    result = {}
    for spec, level in struct.iter_unpack("<HBx", data[8:length]):
        if spec not in offered or spec in result or not decode(spec):
            raise ValueError("inconsistent power entry")
        result[spec] = level
    return result


class TargetReading(NamedTuple):
    summary: str
    valid: bool


def target_reading(data, expected):
    # Packed txpwr_target_max_t: signed quarter-dBm per RF core.
    version, spec, *levels, n = struct.unpack_from("<iH4bB", data)
    if version not in (0, 1):
        return TargetReading("unavailable (unrecognized header)", False)
    summary = f"version={version} reported={spec:#06x} cores={n}"
    if spec != expected:
        return TargetReading(f"unavailable ({summary} channel mismatch)", False)
    if not 1 <= n <= 4:
        return TargetReading(f"unavailable ({summary} invalid core count)", False)
    # Keep boundary values for diagnosis only. Never convert them to dBm
    # or accept a partial set of cores as the reference for a trial.
    invalid = [str(i) for i, v in enumerate(levels[:n]) if abs(v) >= 127]
    if invalid:
        raw = ",".join(map(str, levels[:n]))
        return TargetReading(f"unavailable ({summary} raw_i8={raw} "
                             f"invalid_core_index={','.join(invalid)})", False)
    return TargetReading(summary + " target_dBm=" + ",".join(f"{v / 4:g}" for v in levels[:n]), True)


def target_report(data, expected):
    return target_reading(data, expected).summary


def power_report(query):
    before = query("country")[:12]
    current, = struct.unpack_from("<I", query("chanspec"))
    offered = specs(query("chanspecs"))
    if not decode(current) or current not in offered:
        raise ValueError("current channel unavailable")
    rows = [f"{country(before)} chanspec={current:#06x}"]
    for name in POWER:
        try:
            data = query(name)
            if name == "txpwr_target_max":
                rows.append(f"{name} " + target_report(data, current))
            else:
                table = power_table(data, offered)
                rows.append(f"{name} entries={len(table)}/{len(offered)} "
                            f"current_raw={table.get(current, 'unknown')}")
        except subprocess.CalledProcessError as exc:
            error = re.search(rb"\((-?[0-9]+)\)\s*$", exc.stderr or b"")
            rows.append(f"{name} unavailable error={int(error[1]) if error else 'unknown'}")
        except (ValueError, struct.error):
            rows.append(f"{name} unavailable (format or channel mismatch)")
    if (struct.unpack_from("<I", query("chanspec"))[0] != current or
            query("country")[:12] != before):
        raise ValueError("channel or country changed during sampling")
    print(*rows, sep="\n")
    print("Firmware targets only. No radiated power measurement.")


def main():
    if len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--power"]) or not Path(sys.argv[1]).is_absolute():
        sys.exit("Usage: python3 -I vht80.py /absolute/path/to/iw [--power]")
    devices = []
    for path in Path("/sys/class/net").iterdir():
        pci = path / "device"
        if not (path / "phy80211").exists() or (pci / "driver").resolve().name != "brcmfmac":
            continue
        if tuple((pci / k).read_text().strip() for k in
                 ("vendor", "device", "subsystem_vendor", "subsystem_device")) == BOARD:
            devices.append(path.name)
    if len(devices) != 1:
        sys.exit("Expected one BCM43602 Apple 0173 interface")
    iw = [sys.argv[1], "dev", devices[0]]

    def run(*args, data=b""):
        return subprocess.run(iw + list(args), input=data, capture_output=True,
                              check=True, timeout=5, env={"LC_ALL": "C"}).stdout

    def query(key, spec=None):
        data = request(key, spec)
        raw = run("vendor", "recvbin", "0x001018", "0x1", "-", data=data)
        return reply(raw, len(data) - 20)

    for action in ("info", "link"):
        for line in run(action).decode("ascii", "replace").splitlines():
            if re.match(r"^\s+(channel [0-9]+ \(|signal: |[rt]x bitrate: |freq: )", line):
                print(line.strip())
    if sys.argv[2:]:
        power_report(query)
    else:
        report(query)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"iw failed (status {e.returncode}). Check CAP_NET_ADMIN and vendor command support.")
    except (ValueError, OSError, subprocess.TimeoutExpired) as e:
        sys.exit(f"Firmware query failed ({type(e).__name__})")
