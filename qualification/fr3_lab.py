# SPDX-License-Identifier: MIT
"""BCM43602 French channel inventories. Isolated, bounded, never auto-select a revision."""
import fcntl
import os
import re
import signal
import struct
import subprocess
import sys
import time
from pathlib import Path

import vht80

IFACE = "wlp3s0"
NET = Path("/sys/class/net") / IFACE
# vbfox/brcmfmac-country-tables 9a45979, ask-linux.py, plus the installed
# regrev 245. A candidate is not necessarily supported or suitable for RF use.
REVISIONS = (0, 1, 2, 3, 4, 5, 245, *range(256, 262), *range(512, 516), *range(768, 772))
PROFILES = {rev: struct.pack("<4si4s", b"FR", rev, b"FR") for rev in REVISIONS}
FR0 = PROFILES[0]
DFS_REVISIONS = (2, 5, 258, 514, 770)
MODES = {"--compare-offline": (3,), "--matrix-offline": REVISIONS[1:],
         "--dfs-offline": DFS_REVISIONS, "--targets-offline": DFS_REVISIONS}
ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError, struct.error)
stop_requested = False


def request_stop(*_):
    global stop_requested
    stop_requested = True


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args, data=b"", timeout=6):
    return subprocess.run(args, input=data, capture_output=True, check=True, start_new_session=True,
                          timeout=timeout, env={"LC_ALL": "C", "PATH": os.environ["PATH"]}).stdout


def nm(*args):
    return run("nmcli", "--wait", "12", *args, timeout=16).decode().strip()


def global_fr():
    lines = run("iw", "reg", "get").splitlines()
    check(lines[:2] == [b"global", b"country FR: DFS-ETSI"], "Expected FR DFS-ETSI")
    return lines


def failure(exc):
    """Keep arguments, network identifiers and external error text private."""
    if isinstance(exc, RuntimeError):
        return str(exc)
    if isinstance(exc, (subprocess.CalledProcessError, subprocess.TimeoutExpired)):
        cmd = exc.cmd[0] if isinstance(exc.cmd, (tuple, list)) and exc.cmd else None
        op = getattr(exc, "operation", cmd if cmd in ("iw", "ip", "nmcli") else "command")
        if isinstance(exc, subprocess.TimeoutExpired):
            return f"{op} timeout"
        match = re.search(rb"\((-?[0-9]{1,4})\)\s*$", exc.stderr or b"")
        return f"{op} status={exc.returncode}" + (f" error={int(match[1])}" if match else "")
    return type(exc).__name__


def vendor(data):
    try:
        raw = run("iw", "dev", IFACE, "vendor", "recvbin", "0x001018", "0x1", "-", data=data)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        cmd, = struct.unpack_from("<I", data)
        exc.operation = {37: "GET radio", 38: "SET radio"}.get(cmd, "iw vendor")
        name = data[20:].split(b"\0", 1)[0]
        if cmd in (262, 263) and name in (b"chanspec", b"country", b"chanspecs", b"ver",
                                          b"per_chan_info", b"txpwr_target_max"):
            exc.operation = ("GET " if cmd == 262 else "SET ") + name.decode("ascii")
        raise
    return vht80.reply(raw, len(data) - 20)


def dcmd(cmd, payload, write):
    return vendor(struct.pack("<5I", cmd, len(payload), 20, int(write), 0) + payload)


def radio():
    return struct.unpack("<I", dcmd(37, bytes(4), False))[0]


def block(disabled):
    # WLC_SET_RADIO: high half selects only WL_RADIO_SW_DISABLE.
    dcmd(38, struct.pack("<I", 0x10000 | int(disabled)), True)


def set_fr(value):
    check(value in PROFILES.values(), "Unexpected profile")
    dcmd(263, b"country\0" + value, True)


def country():
    return vendor(vht80.request("country"))[:12]


def isolated():
    check(not int((NET / "flags").read_text(), 0) & 1, "Interface is up")
    check(nm("-g", "GENERAL.NM-MANAGED", "device", "show", IFACE) == "no", "Device managed")
    check(radio() & 1, "Radio block not confirmed")


def inventory(expected):
    isolated()
    check(country() == expected, "Unexpected firmware country before read")
    values = tuple(sorted(vht80.specs(vendor(vht80.request("chanspecs")))))
    check(values and len(values) == len(set(values)) and all(map(vht80.decode, values)),
          "Empty, duplicate or unrecognized chanspec")
    check(country() == expected, "Country changed during read")
    isolated()
    return values


def public_apple_entries():
    # Public wdutil observation on 0173. Comparison only. Never sent to a device.
    low = [*range(36, 65, 4), *range(149, 162, 4)]
    five = {20: [*low, *range(100, 141, 4), 165],
            40: [*low, *range(100, 137, 4)], 80: [*low, *range(100, 129, 4)]}
    return ({(2, 20, p) for p in range(1, 14)} |
            {(5, w, p) for w, channels in five.items() for p in channels})


def describe(values):
    table = vht80.channel_inventory(values)
    wide = table.get((5, 80), set())
    primaries = sorted(p for p, c in wide if c == 106)
    entries = {(b, w, p) for (b, w), pairs in table.items() for p, _ in pairs}
    apple = public_apple_entries()
    counts = "/".join(str(len(table.get(k, ()))) for k in
                      [(2, 20), (2, 40), (5, 20), (5, 40), (5, 80)])
    centers = ",".join(str(c) for c in sorted({c for _, c in wide})) or "-"
    block = ",".join(map(str, primaries)) or "-"
    return (f"total={len(values)} counts={counts} centers80={centers} "
            f"primary106={block} apple_shared={len(entries & apple)}/{len(apple)} "
            f"extra_specs={len(values) - len(entries & apple)}")


def channel_flags(values):
    """Report only the four observed 20 MHz constituents. Never tune a channel."""
    flags = []
    for primary in vht80.TARGET:
        spec = 0xd000 | primary
        if spec not in values:
            flags.append("-")
            continue
        try:
            raw = vendor(vht80.request("per_chan_info", spec))
        except subprocess.CalledProcessError:
            flags.append("?")
            continue
        flags.append(hex(struct.unpack_from("<I", raw)[0]))
    return ",".join(flags)


def dfs_reference(lines):
    """Compare the global Linux rules with the expected French DFS bands."""
    rules = []
    for line in lines[2:]:
        if not line.strip() or line.startswith(b"phy#"):
            break
        limits = re.match(rb"\s*\((\d+) - (\d+) @ ", line)
        if limits:
            rules.append((*map(int, limits.groups()), b"DFS" in line.split(b", ")))
    radar = set()
    for ch in vht80.FR_5G20:
        freq = 5000 + 5 * ch
        matches = [dfs for lo, hi, dfs in rules if lo <= freq - 10 and freq + 10 <= hi]
        check(len(matches) == 1, "Missing or ambiguous FR 20 MHz rule")
        if matches[0]:
            radar.add(ch)
    check(radar == set(vht80.FR_5G20[4:]), "Unexpected FR DFS ranges")
    return radar


def dfs_flags(values):
    """Use only the actual HT20 words returned by this trial. No retuning."""
    readings = {}
    for spec in values:
        if spec & 0xff00 != 0xd000:
            continue
        ch = spec & 255
        check(ch in vht80.FR_5G20, "Unexpected 5 GHz HT20 channel")
        check(not stop_requested, "Stop requested")
        try:
            raw = vendor(vht80.request("per_chan_info", spec))
            readings[ch] = struct.unpack_from("<I", raw)[0]
        except subprocess.CalledProcessError:
            readings[ch] = None
    return readings


def dfs_summary(readings, radar):
    # Linux brcmu_wifi.h: VALID_HW, VALID_SW, BAND_5G, RADAR, INACTIVE,
    # PASSIVE and RESTRICTED. Retain all other bits in the raw grouping.
    groups = {}
    issues = {}
    for ch in vht80.FR_5G20:
        mask = readings.get(ch)
        if mask is None:
            issues.setdefault("unread" if ch in readings else "absent", []).append(ch)
            continue
        groups.setdefault(mask, []).append(ch)
        if mask & 7 != 7:
            issues.setdefault("invalid", []).append(ch)
        if ch in radar and not mask & 8:
            issues.setdefault("missing_radar", []).append(ch)
        if ch not in radar and mask & 8:
            issues.setdefault("extra_radar", []).append(ch)
        if mask & 0x10:
            issues.setdefault("inactive", []).append(ch)
        if ch in radar and not mask & 0x20:
            issues.setdefault("not_passive", []).append(ch)
        if mask & 0x40:
            issues.setdefault("restricted", []).append(ch)
        if mask & ~0x7f:
            issues.setdefault("other_bits", []).append(ch)
    fields = [f"{mask:#x}=" + ",".join(map(str, channels))
              for mask, channels in sorted(groups.items())]
    fields += [name + "=" + ",".join(map(str, channels)) for name, channels in issues.items()]
    return " ".join(fields) + (" review" if issues else " flags_consistent")


def apple_dfs(values, radar):
    """Compare public Apple entries by primary under Linux FR rules, not Apple flags."""
    table = vht80.channel_inventory(values)
    shared = []
    for width in (20, 40, 80):
        reference = {p for b, w, p in public_apple_entries() if b == 5 and w == width and p in radar}
        actual = {p for p, _ in table.get((5, width), ())}
        shared.append(f"{len(reference & actual)}/{len(reference)}")
    target = (100, 106) in table.get((5, 80), ())
    return ("apple_dfs20,40,80=" + ",".join(shared) +
            " apple_100_80_in_table=" + ("yes" if target else "no"))


class RestoreError(RuntimeError):
    """Do not enable the radio or let NetworkManager reconnect."""


def current_spec():
    return struct.unpack_from("<I", vendor(vht80.request("chanspec")))[0]


def reference_snapshot(phase, *, connected=True):
    """Keep only measurements. Do not copy network or device identifiers."""
    spec = current_spec()
    try:
        summary = vht80.target_report(vendor(vht80.request("txpwr_target_max")), spec)
    except subprocess.CalledProcessError as exc:
        if not re.search(rb"\(-52\)\s*$", exc.stderr or b""):
            raise
        summary = "unavailable " + failure(exc)
    lines = run("iw", "dev", IFACE, "link").decode("ascii", "replace").splitlines() if connected else []
    metrics = [m.group(0) for line in lines if (m := re.match(
        r"^(?:signal: -?[0-9]+ dBm|(?:rx|tx) bitrate: [0-9.]+ MBit/s)", line.strip()))]
    check(country() == FR0 and current_spec() == spec, "FR/0 state changed during snapshot")
    print(phase, "FR/0", f"chanspec={spec:#06x}", *metrics, summary, flush=True)


def offline_channel(spec, offered, expected):
    """Only change the volatile channel while isolated. Never enable transmission."""
    check(spec in offered, "Unlisted channel")
    isolated()
    check(country() == expected, "Unexpected country before channel selection")
    if current_spec() != spec:
        dcmd(263, b"chanspec\0" + struct.pack("<I", spec), True)
        for _ in range(10):
            if current_spec() == spec:
                break
            time.sleep(0.05)
    isolated()
    check(country() == expected and current_spec() == spec, "Channel selection not confirmed")


def target_sample(spec, expected):
    # A previous channel can remain in the power report during a transition.
    for _ in range(8):
        check(not stop_requested, "Stop requested")
        try:
            data = vendor(vht80.request("txpwr_target_max"))
        except subprocess.CalledProcessError as exc:
            if not re.search(rb"\(-52\)\s*$", exc.stderr or b""):
                raise
            reading = vht80.TargetReading("unavailable " + failure(exc), False)
            break
        reading = vht80.target_reading(data, spec)
        if struct.unpack_from("<H", data, 4)[0] == spec:
            break
        time.sleep(0.05)
    isolated()
    check(country() == expected and current_spec() == spec, "Channel changed during measurement")
    return reading


def target_pair(values, expected):
    # Select only the exact channel 100 words returned by the current table.
    offered = {vht80.decode(v): v for v in values}
    checks = [(40, 102, 100)]
    if expected != FR0:
        checks.append((80, 106, 100))
    for ch in vht80.TARGET:
        word = offered.get((20, ch, ch))
        check(word is not None, "Missing channel 100 block constituent")
        raw = vendor(vht80.request("per_chan_info", word))
        check(struct.unpack_from("<I", raw)[0] == 0x2f, "DFS flags differ from offline survey")
    check(all(key in offered for key in checks), "Channel 100 width not offered")
    reports = []
    try:
        for key in checks:
            check(not stop_requested, "Stop requested")
            spec = offered[key]
            offline_channel(spec, values, expected)
            reading = target_sample(spec, expected)
            reports.append(vht80.TargetReading(f"{key[0]}MHz " + reading.summary, reading.valid))
    finally:
        # Return to a width common to both tables before restoring FR/0.
        if expected != FR0:
            offline_channel(offered[checks[0]], values, expected)
    return reports


def compare(baseline, rev, *, dfs=False, saved=None):
    check(rev in PROFILES and rev != 0, "Invalid trial")
    if saved is not None:
        check(rev in DFS_REVISIONS and saved in baseline and not dfs, "Invalid target trial")
    global_fr()
    isolated()
    check(country() == FR0, "Expected FR/0 before trial")
    check(not stop_requested, "Stop requested")
    try:
        try:
            set_fr(PROFILES[rev])
        except subprocess.CalledProcessError as exc:
            # iw can return EBADE for an unsupported revision. Other failures
            # (including timeouts and transport problems) terminate the run.
            if re.search(rb"\(-52\)\s*$", exc.stderr or b""):
                return None
            raise
        values = inventory(PROFILES[rev])
        if saved is not None:
            return values, target_pair(values, PROFILES[rev])
        flags = dfs_flags(values) if dfs else channel_flags(values)
        isolated()
        check(country() == PROFILES[rev], "Country changed while reading flags")
        return values, flags
    finally:
        # Even a failed command may have reached the device. Read back the
        # exact baseline, including both 2.4 GHz HT40 sidebands, every time.
        try:
            set_fr(FR0)
            check(inventory(FR0) == baseline, "Original table not restored")
            global_fr()
            if saved is not None:
                offline_channel(saved, baseline, FR0)
        except ERRORS as exc:
            raise RestoreError("FR/0 restoration could not be verified") from exc


def target_matrix(baseline, radar):
    deadline = time.monotonic() + 90
    saved = current_spec()
    check(saved in baseline, "Cannot verify the initial offline channel")
    print("macOS FR 100/80 TX PHY 702 Mbps. Apple power unknown.")
    print("Offline firmware targets only. No association, throughput or EIRP measurement.")
    print(f"Radio blocked FR/0 saved={saved:#06x} checking 100/40", flush=True)
    completed = []
    try:
        target_trials(baseline, radar, saved, deadline, completed)
    finally:
        print(f"Complete 40+80 MHz target pairs: {len(completed)}/{len(DFS_REVISIONS)} "
              f"revisions={','.join(map(str, completed)) or '-'}", flush=True)


def target_trials(baseline, radar, saved, deadline, completed):
    try:
        reference, = target_pair(baseline, FR0)
    finally:
        try:
            offline_channel(saved, baseline, FR0)
        except ERRORS as exc:
            raise RestoreError("Original channel not restored") from exc
    print("FR/0", reference.summary, flush=True)
    check(reference.valid, "No reliable offline FR/0 reference")
    for rev in DFS_REVISIONS:
        check(time.monotonic() < deadline, "Time budget reached")
        check(dfs_reference(global_fr()) == radar, "FR DFS rules changed")
        print(f"Checking FR/{rev}", flush=True)
        result = compare(baseline, rev, saved=saved)
        if result is None:
            print(f"FR/{rev} set_error=-52 FR/0=restored", flush=True)
        else:
            print(f"FR/{rev}", *(r.summary for r in result[1]), "FR/0=restored", flush=True)
            if len(result[1]) == 2 and all(r.valid for r in result[1]):
                completed.append(rev)
    if current_spec() != saved:
        raise RestoreError("Original offline channel changed")
    check(len(completed) == len(DFS_REVISIONS), "Incomplete target comparison")


def dfs_matrix(baseline, radar):
    deadline = time.monotonic() + 90
    base = dfs_flags(baseline)
    isolated()
    check(country() == FR0, "Country changed while reading FR/0")
    print("macOS reference FR 5g100/80 NSS=3 TX_PHY=702Mbps. Apple DFS flags unknown.")
    print("FR/0", apple_dfs(baseline, radar), dfs_summary(base, radar), flush=True)
    for rev in DFS_REVISIONS:
        check(not stop_requested, "Stop requested")
        check(time.monotonic() < deadline, "Time budget reached")
        check(dfs_reference(global_fr()) == radar, "FR DFS rules changed")
        result = compare(baseline, rev, dfs=True)
        if result is None:
            print(f"FR/{rev} set_error=-52 FR/0=restored", flush=True)
            continue
        values, flags = result
        changed = [str(ch) for ch in vht80.FR_5G20 if ch in flags and ch in base
                   and flags[ch] is not None and base[ch] is not None and flags[ch] != base[ch]]
        print(f"FR/{rev}", apple_dfs(values, radar), dfs_summary(flags, radar),
              "changed_vs_0=" + (",".join(changed) or "-"), "FR/0=restored", flush=True)
    print("Offline channel flags only. No radar, CAC or RF power test.", flush=True)


def matrix(baseline, revisions):
    groups = {baseline: [0]}
    print("counts=2g20/2g40/5g20/5g40/5g80 flags=100,104,108,112")
    print("FR/0", describe(baseline), "flags=" + channel_flags(baseline), flush=True)
    refused = []
    deadline = time.monotonic() + 90
    for rev in revisions:
        check(not stop_requested, "Stop requested")
        check(time.monotonic() < deadline, "Time budget reached")
        result = compare(baseline, rev)
        if result is None:
            refused.append(rev)
            print(f"FR/{rev} set_error=-52 FR/0=restored", flush=True)
            continue
        values, flags = result
        groups.setdefault(values, []).append(rev)
        print(f"FR/{rev}", describe(values), "flags=" + flags, "FR/0=restored", flush=True)
    for group in groups.values():
        print("Identical chanspecs:", ",".join(map(str, group)))
    print("Completed. SET errors (-52):", ",".join(map(str, refused)) or "none", flush=True)


def check_device():
    check(Path("/sys/class/dmi/id/product_name").read_text().strip() == "MacBookPro14,3"
          and os.uname().release == "6.18.70", "Wrong model or kernel")
    pci = NET / "device"
    check((pci / "driver").resolve().name == "brcmfmac" and
          tuple((pci / k).read_text().strip() for k in
                ("vendor", "device", "subsystem_vendor", "subsystem_device")) == vht80.BOARD
          and list((pci / "net").iterdir()) == [pci / "net" / IFACE], "Unexpected board or extra interface")
    version = dcmd(262, b"ver\0".ljust(256, b"\0"), False).split(b"\0")[0]
    check(b"7.35.177.61" in version and b"01-ea662a8c" in version, "Wrong firmware")
    check(country() == FR0 and radio() == 0, "Expected FR/0 and active radio")


def main():
    check_device()
    rules = global_fr()
    dfs = sys.argv[1] == "--dfs-offline"
    targets = sys.argv[1] == "--targets-offline"
    radar = dfs_reference(rules) if dfs or targets else None
    if targets:
        check(vht80.decode(current_spec()) == (40, 102, 100), "Expected FR/0 on 100/40")
        reference_snapshot("Connected before")
    check(nm("-g", "GENERAL.NM-MANAGED", "device", "show", IFACE) == "yes", "Not managed")
    uuid = nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE)
    check(re.fullmatch(r"[a-f0-9-]{36}", uuid), "No active connection")
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, request_stop)
    print("Disconnecting Wi-Fi for offline comparison...", flush=True)
    safe, touched = True, False
    try:
        nm("device", "set", IFACE, "managed", "no")
        run("ip", "link", "set", "dev", IFACE, "down")
        time.sleep(3)
        check(country() == FR0 and not radio() & 1, "State changed on disconnect")
        if targets:
            reference_snapshot("Disconnected before radio block", connected=False)
        touched = True
        block(True)
        baseline = inventory(FR0)
        safe = False
        try:
            if targets:
                target_matrix(baseline, radar)
            elif dfs:
                dfs_matrix(baseline, radar)
            else:
                matrix(baseline, MODES[sys.argv[1]])
        except RestoreError:
            raise
        except ERRORS:
            # compare() either made no write or verified a full rollback.
            # Verify independently before allowing reconnection on error.
            check(inventory(FR0) == baseline, "Baseline changed")
            global_fr()
            safe = True
            raise
        safe = True
    finally:
        if safe:
            if touched:
                global_fr()
                check(country() == FR0, "FR/0 not confirmed")
                block(False)
                check(not radio() & 1, "Radio still disabled")
            nm("device", "set", IFACE, "managed", "yes")
            if nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE) != uuid:
                nm("connection", "up", "uuid", uuid, "ifname", IFACE)
            for _ in range(24):
                if nm("-g", "GENERAL.STATE", "device", "show", IFACE).startswith("100 "):
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError("Reconnect timeout")
            check(nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE) == uuid,
                  "Not connected to original network")
            check(country() == FR0, "Country changed on reconnect")
            print("FR/0 restored. Original network reconnected.")
            if targets:
                reference_snapshot("Connected after")
        else:
            print("No automatic reconnect. Reboot into GEN 30.", file=sys.stderr)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in MODES or os.geteuid() != 0:
            sys.exit("Requires root and one of " + ", ".join(MODES) + " (temporary Wi-Fi outage)")
        with open("/run/mbp143-fr3.lock", "a", encoding="ascii") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            main()
    except ERRORS as exc:
        # Do not log command arguments, UUIDs or raw firmware responses.
        sys.exit(f"Stopped: {failure(exc)}. "
                 "If Wi-Fi remains down, reboot into GEN 30.")
