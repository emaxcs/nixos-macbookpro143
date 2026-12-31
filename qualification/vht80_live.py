# SPDX-License-Identifier: MIT
"""Explicit French BCM43602 lab trials. Never installed by a hardware profile."""
import contextlib
import fcntl
import os
import re
import select
import signal
import statistics
import struct
import subprocess
import sys
import time
from typing import NamedTuple

import fr3_lab as lab
import vht80
from fr3_lab import IFACE, FR0, PROFILES, check, nm, run

DOWN, UP = 20_000_000, 4_000_000
WINDOW = 5.0
MAX_SAMPLES = 4
MANUAL_SECONDS = 300
MANUAL_PROFILES = (0, *lab.DFS_REVISIONS)
# WL_GET_RADIO returns a bitmap. In particular, minimum power consumption
# (MPC) can be active until a disconnected interface is brought back up.
RADIO_SW = 1 << 0
RADIO_MPC = 1 << 2
MODES = ("--check", "--control-speed", "--lab-both-speed", "--resume-lab-speed")
MAC = r"(?:[a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}"


class AP(NamedTuple):
    address: str
    freq: int

    @property
    def band(self):
        return "5GHz" if self.freq == 5500 else "2.4GHz"


class LinkError(RuntimeError):
    """Missing or roaming BSS. Never count the wrong band as a measurement."""


def status(*fields):
    """A closed terminal must not interrupt radio and connection recovery."""
    try:
        print(*fields, flush=True)
    except (OSError, ValueError):
        lab.request_stop()


def localize(fr, en):
    lang = os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG", "")
    return fr if lang.lower().startswith("fr") else en


def cached(refresh=False):
    # Keep identifiers in memory only. Match the escaped SSID without splitting it.
    data = nm("-t", "-e", "yes", "-f", "IN-USE,FREQ,SIGNAL,BSSID,SSID",
              "device", "wifi", "list", "ifname", IFACE, "--rescan", "yes" if refresh else "no")
    for line in data.splitlines():
        m = re.fullmatch(r"(\*?):(\d+) MHz:(\d+):((?:[\da-fA-F]{2}\\:){5}[\da-fA-F]{2}):(.+)", line.lstrip())
        if m:
            yield bool(m[1]), m[5], int(m[3]), AP(m[4].replace("\\:", ":").lower(), int(m[2]))


def select_aps(rows, *, require_low=True):
    rows = list(rows)
    active = [r for r in rows if r[0]]
    check(len(active) == 1 and active[0][3].freq == 5500, "Start on channel 100")
    _, name, _, high = active[0]
    low = [(signal, ap) for _, ssid, signal, ap in rows if ssid == name
           and ap.address != high.address and ap.freq in range(2412, 2473, 5)]
    check(low or not require_low, "No 2.4 GHz BSS for the current network in the NetworkManager cache")
    return high, max(low)[1] if low else None


def verify_rules(low):
    lab.dfs_reference(lab.global_fr())
    phy = (lab.NET / "phy80211" / "index").read_text().strip()
    check(phy.isdecimal(), "Missing PHY")
    text = run("iw", "phy", "phy" + phy, "channels").decode("ascii", "replace")
    blocks = re.split(r"(?m)^\s*\* ", text)
    frequencies = [5500, 5520, 5540, 5560]
    if low is not None:
        frequencies.append(low.freq)
    for freq in frequencies:
        section = next((b for b in blocks if b.startswith(f"{freq} MHz [")), "")
        power = re.search(r"Maximum TX power: ([\d.]+) dBm", section)
        check(power and 0 < float(power[1]) <= 20 and "disabled" not in section
              and "20MHz" in section, "Unexpected channel limits")
        if freq >= 5500:
            check("Radar detection" in section and "VHT80" in section and
                  re.search(r"DFS state: (usable|available)\b", section), "DFS/VHT80 unavailable")


def preflight(refresh=False, *, require_low=True):
    check(nm("-g", "GENERAL.NM-MANAGED", "device", "show", IFACE) == "yes" and
          nm("-g", "GENERAL.AUTOCONNECT", "device", "show", IFACE) == "yes",
          "Expected managed Wi-Fi with automatic connection")
    uuid = nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE)
    check(re.fullmatch(r"[a-f0-9-]{36}", uuid), "No active connection")
    for key, allowed in (("mode", ("infrastructure",)), ("band", ("", "--")),
                         ("channel", ("0", "", "--")), ("bssid", ("", "--"))):
        check(nm("-g", "802-11-wireless." + key, "connection", "show", "uuid", uuid) in allowed,
              "Need one unrestricted infrastructure profile for both bands")
    high, low = select_aps(cached(refresh), require_low=require_low)
    verify_rules(low)
    print(f"FR DFS-ETSI, 5GHz={high.freq} MHz" + (f" 2.4GHz={low.freq} MHz" if low else ""))
    return uuid, high, low


def verify_inventory(base, values, rev):
    base_set, trial = set(base), set(values)
    check(len(base) == len(base_set) == 68 and all(
        vht80.decode(v) and vht80.decode(v)[0] in (20, 40) for v in base),
        "Unexpected FR/0 reference table")
    if rev:
        extra = trial - base_set
        # Compare decoded sets only. Never construct or write a chanspec.
        expected = {(80, c, c + delta) for c in (42, 58, 106, 122)
                    for delta in (-6, -2, 2, 6)}
        check(rev in lab.DFS_REVISIONS and len(values) == 84 and base_set < trial
              and {vht80.decode(v) for v in extra} == expected, "Unexpected trial channels")
    else:
        check(values == base, "FR/0 table changed")
    flags = lab.dfs_flags(values)
    check(flags == {ch: 7 if ch <= 48 else 0x2f for ch in vht80.FR_5G20},
          "Offline DFS flags changed")


def auto_power():
    # Linux brcmf_cfg80211_set_tx_power: 127 = automatic, no override.
    data = lab.dcmd(262, b"qtxpower\0".ljust(32, b"\0"), False)
    check(struct.unpack_from("<I", data)[0] == 127, "Expected automatic qtxpower")


def link_data(ap, info, link):
    assoc = re.search(r"^Connected to (" + MAC + r")\b", link)
    if not assoc or assoc[1].lower() != ap.address:
        raise LinkError("Different BSS" if assoc else "Disconnected")
    m = re.search(r"channel (\d+) \((\d+) MHz\), width: (\d+) MHz, center1: (\d+) MHz", info)
    if not m or int(m[2]) != ap.freq:
        raise LinkError("Channel changed")
    primary, freq, width, center_mhz = map(int, m.groups())
    offset = 5000 if freq == 5500 else 2407
    check(freq == offset + primary * 5 and (center_mhz - offset) % 5 == 0,
          "Inconsistent channel frequencies")
    def metric(key):
        value = re.search(r"(?m)^\s*" + key + r": (-?\d+(?:\.\d+)?)", link)
        return value[1] if value else "NA"
    return (width, (center_mhz - offset) // 5, primary), (
        f"signal_dBm={metric('signal')} PHY_RX/TX_Mbps={metric('rx bitrate')}/{metric('tx bitrate')}")


def snapshot(ap, rev, table):
    check(lab.country() == PROFILES[rev], "Firmware revision changed after association")
    radio = lab.radio()
    check(radio == 0, f"FR/{rev} associated radio={radio:#x}, refusing transfer")
    spec = lab.current_spec()
    auto_power()
    info, link = (run("iw", "dev", IFACE, action).decode("ascii", "replace")
                  for action in ("info", "link"))
    iw, rates = link_data(ap, info, link)
    check(lab.current_spec() == spec and lab.country() == PROFILES[rev],
          "Channel or country changed during reading")
    check(spec in table and vht80.decode(spec) == iw, "Firmware and iw disagree")
    return spec, rates


def transfer(upload):
    size = UP if upload else DOWN
    args = ["curl", "--disable", "--silent", "--fail", "--proto", "=https",
            "--noproxy", "*", "--interface", "if!" + IFACE, "--connect-timeout", "4",
            "--max-time", "10", "--max-filesize", str(max(size, 4096)),
            "--output", "/dev/null", "--write-out",
            "%{response_code} %{size_download} %{size_upload} %{time_total}"]
    if upload:
        args += ["--header", "Content-Type: application/octet-stream", "--header", "Expect:",
                 "--data-binary", "@-", "https://speed.cloudflare.com/__up"]
    else:
        args += [f"https://speed.cloudflare.com/__down?bytes={size}"]
    try:
        result = run(*args, data=bytes(size) if upload else b"", timeout=12)
    except subprocess.CalledProcessError as exc:
        return f"NA(curl={exc.returncode})"
    except subprocess.TimeoutExpired:
        return "NA(timeout)"
    m = re.fullmatch(rb"(2\d\d) (\d+) (\d+) (\d+(?:\.\d+)?)", result)
    if not m or int(m[3 if upload else 2]) != size or float(m[4]) <= 0:
        return "NA(incomplete)"
    return f"{8 * size / float(m[4]) / 1e6:.2f}"


def measure(ap, rev, table, deadline):
    def guard():
        check(not lab.stop_requested and time.monotonic() < deadline, "Stop requested or time budget reached")
    guard()
    first, initial = snapshot(ap, rev, table)
    width, center, primary = vht80.decode(first)
    print(f"FR/{rev} {ap.band} channel={primary} width={width} center={center} "
          f"center_MHz={center * 5 + (5000 if ap.freq == 5500 else 2407)} "
          f"chanspec={first:#06x} {initial}")
    results = []
    for upload in (False, True):
        samples = []
        start = time.monotonic()
        for i in range(MAX_SAMPLES):
            # Keep the byte budget fixed even on a fast connection. Spread
            # short requests over the window and avoid delays on slow links.
            due = start + WINDOW * i / (MAX_SAMPLES - 1)
            if i >= 2 and time.monotonic() - start >= WINDOW:
                break
            time.sleep(max(0, due - time.monotonic()))
            guard()
            speed = transfer(upload)
            current, rates = snapshot(ap, rev, table)
            if current != first:
                raise LinkError("Width changed during transfer")
            print(f"  HTTPS_{'up' if upload else 'down'}_Mbps={speed} {rates}")
            if speed.startswith("NA"):
                break
            samples.append(float(speed))
        # A first transfer alone is a warm-up, not a sustained measurement.
        median = f"{statistics.median(samples[1:]):.2f}" if len(samples) >= 2 else "NA"
        print(f"  {'up' if upload else 'down'} median_Mbps={median} "
              f"completed={len(samples)} elapsed_s={time.monotonic() - start:.1f}")
        results.append(median)
    return width, *results


def isolate():
    nm("device", "set", IFACE, "autoconnect", "no", "managed", "no")
    run("ip", "link", "set", "dev", IFACE, "down")
    time.sleep(3)
    lab.block(True)
    lab.isolated()


def release_radio(rev):
    """Release our SW bit only. Never force MPC off or clear any other bit."""
    lab.block(False)
    last = None
    for _ in range(20):
        state = lab.radio()
        country = lab.country()
        if state != last:
            status(f"FR/{rev} before NetworkManager radio={state:#x} "
                  f"SW={int(bool(state & RADIO_SW))} MPC={int(bool(state & RADIO_MPC))}")
            last = state
        check(country == PROFILES[rev],
              f"FR/{rev} country changed on release ({vht80.country(country)})")
        # Reject hardware, country and unknown disable bits. MPC=1 on its
        # own is idle, not a reason to prevent NetworkManager from starting.
        check(not state & ~(RADIO_SW | RADIO_MPC), f"FR/{rev} radio inhibited mask={state:#x}")
        if not state & RADIO_SW:
            return
        time.sleep(0.1)
    raise RuntimeError(f"FR/{rev} software block did not clear mask={last:#x}")


def enable(rev, table, low, *, restoring=False):
    lab.isolated()
    if restoring:
        check(rev == 0, "Recovery requires FR/0")
        lab.dfs_reference(lab.global_fr())
    else:
        verify_rules(low)
    check(lab.inventory(PROFILES[rev]) == table, "Table changed before enabling")
    release_radio(rev)
    nm("device", "set", IFACE, "autoconnect", "no", "managed", "yes")
    for _ in range(40):
        state = nm("-g", "GENERAL.STATE", "device", "show", IFACE).split(" ", 1)[0]
        if state.isdecimal() and 30 <= int(state) <= 100:
            break
        time.sleep(0.25)
    else:
        raise RuntimeError(f"FR/{rev} NetworkManager not ready after managed=yes")
    if not restoring:
        if nm("-g", "GENERAL.AUTOCONNECT", "device", "show", IFACE) != "no":
            nm("device", "set", IFACE, "autoconnect", "no")
        check(nm("-g", "GENERAL.AUTOCONNECT", "device", "show", IFACE) == "no",
              "Automatic connection not inhibited")
    check(lab.country() == PROFILES[rev], f"FR/{rev} changed after managed=yes")
    status(f"FR/{rev} NetworkManager ready, state={int(state)} radio={lab.radio():#x}")


@contextlib.contextmanager
def pinned(original, ap):
    """Only modify and delete the new RAM-only NetworkManager profile."""
    name = "mbp143-test-" + os.urandom(10).hex()
    nm("connection", "clone", "--temporary", "uuid", original, name)
    uid = nm("-g", "connection.uuid", "connection", "show", "id", name)
    check(re.fullmatch(r"[a-f0-9-]{36}", uid) and uid != original, "Unexpected temporary UUID")
    try:
        band = "a" if ap.freq == 5500 else "bg"
        channel = (ap.freq - (5000 if band == "a" else 2407)) // 5
        nm("connection", "modify", "--temporary", "uuid", uid,
           "connection.autoconnect", "no", "802-11-wireless.bssid", ap.address,
           "802-11-wireless.band", band, "802-11-wireless.channel", str(channel))
        yield uid
    finally:
        nm("connection", "delete", "uuid", uid)


def associate(uuid, ap, rev, *, restoring=False):
    for i in range(12):
        if not restoring:
            check(not lab.stop_requested, "Stop requested")
        if any(row[3] == ap for row in cached(refresh=i == 4)):
            break
        time.sleep(0.5)
    else:
        raise LinkError("Reference BSS missing from cache")
    check(lab.country() == PROFILES[rev], "Revision changed before connection")
    try:
        nm("connection", "up", "uuid", uuid, "ifname", IFACE, "ap", ap.address)
    except subprocess.CalledProcessError as exc:
        raise LinkError(f"NetworkManager activation status={exc.returncode}") from exc
    if nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE) != uuid:
        raise LinkError("Wrong connection")
    for _ in range(10):
        time.sleep(0.5)
        link = run("iw", "dev", IFACE, "link").decode("ascii", "replace")
        if link.lower().startswith("connected to " + ap.address):
            return
    raise LinkError("BSS not confirmed after 5 s")


def restore_table(base):
    lab.isolated()
    if lab.country() != FR0:
        lab.set_fr(FR0)
    check(lab.inventory(FR0) == base, "Original FR/0 table not restored")
    lab.dfs_reference(lab.global_fr())
    status("FR/0 table restored offline")


def restore_connection(uuid, high, low, base, *, isolate_first):
    if isolate_first:
        # A partial SET may have reached the device. Isolate again before rollback.
        isolate()
        restore_table(base)
        enable(0, base, low, restoring=True)
    original_bss = True
    try:
        # If still associated to the low band, activating the same profile
        # directly can leave NetworkManager on that BSS.
        if nm("-g", "GENERAL.STATE", "device", "show", IFACE).startswith("100 "):
            nm("device", "disconnect", IFACE)
        try:
            associate(uuid, high, 0, restoring=True)
        except (LinkError, subprocess.SubprocessError) as exc:
            # The original profile may still work if the AP moved, the scan
            # cache is empty or the preferred BSS is currently inaccessible.
            check(lab.country() == FR0, "FR/0 required for fallback")
            status("FR/0 preferred BSS unavailable:", lab.failure(exc))
            nm("connection", "up", "uuid", uuid, "ifname", IFACE)
            check(nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE) == uuid
                  and lab.country() == FR0, "Original connection not verified")
            status("FR/0 original network restored without a BSS lock")
        try:
            snapshot(high, 0, base)
        except LinkError:
            check(lab.country() == FR0 and lab.radio() == 0 and
                  nm("-g", "GENERAL.CON-UUID", "device", "show", IFACE) == uuid and
                  nm("-g", "GENERAL.STATE", "device", "show", IFACE).startswith("100 "),
                  "Original network not restored")
            original_bss = False
    finally:
        if lab.country() == FR0:
            nm("device", "set", IFACE, "autoconnect", "yes")
    check(nm("-g", "GENERAL.AUTOCONNECT", "device", "show", IFACE) == "yes",
          "Autoconnect not restored")
    status("FR/0 original network, BSS and autoconnect restored" if original_bss else
          "FR/0 original network and autoconnect restored on a different BSS")
    return original_bss


def connected_table(rev, table):
    values = tuple(sorted(vht80.specs(lab.vendor(vht80.request("chanspecs")))))
    check(lab.country() == PROFILES[rev] and values == table, "Connected firmware table changed")


def reference_table():
    base = tuple(sorted(vht80.specs(lab.vendor(vht80.request("chanspecs")))))
    check(len(base) == len(set(base)) == 68 and vht80.decode(lab.current_spec()) == (40, 102, 100),
          "Start on the GEN 30 FR/0 100/40 reference")
    return base


def start_candidate(rev, base, low):
    check(rev in lab.DFS_REVISIONS and not lab.stop_requested, "Invalid trial or stop requested")
    lab.isolated()
    check(lab.country() == FR0, "Not starting from FR/0")
    lab.set_fr(PROFILES[rev])
    table = lab.inventory(PROFILES[rev])
    verify_inventory(base, table, rev)
    enable(rev, table, low)
    return table


def manual_args(args):
    choices = tuple(map(str, MANUAL_PROFILES))
    check(len(args) in (2, 4) and args[0] in ("--profile", "--profil") and args[1] in choices
          and (len(args) == 2 or (args[2] == "--band" and args[3] in ("5", "2.4"))),
          "Usage: --profile {" + ",".join(choices) + "} [--band 5|2.4]")
    return int(args[1]), args[3] if len(args) == 4 else "5"


def boot_seconds():
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def manual_window(ap, rev, table, low):
    """No traffic generator. Only sample local link state while the operator tests."""
    verify_rules(low)
    connected_table(rev, table)
    first, rates = snapshot(ap, rev, table)
    width, center, primary = vht80.decode(first)
    center_mhz = center * 5 + (5000 if ap.freq == 5500 else 2407)
    status(f"FR/{rev} {ap.band} channel={primary} width={width} MHz center={center} "
           f"center_MHz={center_mhz} chanspec={first:#06x} {rates}")
    if ap.freq == 5500:
        # Pin the primary via NetworkManager. Width is negotiated by the AP
        # and firmware. Reject a fallback instead of overriding the channel.
        expected = (80, 106, 100) if rev else (40, 102, 100)
        check((width, center, primary) == expected,
              f"FR/{rev} expected 100/{expected[0]} center {expected[1]}. Test cancelled")
    status(localize("Prêt. Lance ton Speedtest. Entrée ou Ctrl+C pour terminer. Retour à FR/0 dans 5 min.",
                    "Ready. Run your own speed test. Enter or Ctrl+C to finish. FR/0 in 5 minutes."))
    start = boot_seconds()
    deadline, next_sample = start + MANUAL_SECONDS, start + 5
    while not lab.stop_requested:
        now = boot_seconds()
        if now >= deadline:
            status(localize("Délai de 5 minutes atteint.", "5-minute timeout."))
            break
        if now >= next_sample:
            verify_rules(low)
            spec, rates = snapshot(ap, rev, table)
            check(spec == first, "Link width or channel changed")
            status(f"FR/{rev} {ap.band} {width} MHz {rates}  {int(deadline-now)} s")
            next_sample = now + 5
            continue
        # A readable TTY means a complete line or EOF. Keep signal latency bounded.
        if select.select([sys.stdin], [], [], min(0.5, deadline - now))[0]:
            sys.stdin.readline()
            break


def manual(uuid, high, low, rev, band):
    check(rev in MANUAL_PROFILES and band in ("5", "2.4"), "Invalid manual profile")
    ap = high if band == "5" else low
    check(ap is not None, "Requested band unavailable")
    base = reference_table()
    if not rev and ap == high:
        manual_window(high, 0, base, low)
        return
    snapshot(high, 0, base)
    with pinned(uuid, ap) as trial:
        check(not lab.stop_requested, "Stop requested")
        try:
            table = base
            if rev:
                isolate()
                check(lab.inventory(FR0) == base, "FR/0 changed on disconnect")
                verify_inventory(base, base, 0)
                table = start_candidate(rev, base, low)
            else:
                nm("device", "disconnect", IFACE)
            associate(trial, ap, rev)
            manual_window(ap, rev, table, low)
        finally:
            status(localize("Restauration du Wi-Fi en FR/0...", "Restoring FR/0 Wi-Fi..."))
            try:
                restore_connection(uuid, high, low, base, isolate_first=bool(rev))
            except lab.ERRORS as exc:
                raise lab.RestoreError("Recovery unconfirmed, reboot GEN 30. " + lab.failure(exc)) from exc


def campaign(uuid, high, low, trials, *, resume=False):
    check(not resume or trials, "Resume requires lab mode")
    rows = []
    try:
        with contextlib.ExitStack() as stack:
            profiles = {ap: stack.enter_context(pinned(uuid, ap))
                        for ap in ((high, low) if trials else (low,))}
            run_matrix(uuid, high, low, trials, profiles, rows, resume)
    finally:
        summary(rows, trials, resume)


def summary(rows, trials, resume=False):
    print("FR band width_MHz HTTPS_down_Mbps HTTPS_up_Mbps")
    for row in rows:
        print(*row)
    count = 12 if resume else 14 if trials else 2
    valid = sum(row[2] != "NA" for row in rows)
    speeds = sum(not any(v.startswith("NA") for v in row[-2:]) for row in rows)
    print(f"Link samples={valid}/{count} complete_speed_pairs={speeds}/{count} "
          f"skipped={len(rows)-valid} not_completed={count-len(rows)}")
    if trials:
        wide = [r[0] for r in rows if r[1] == "5GHz" and r[2] == 80]
        print("100/80 confirmed by iw and firmware, FR revisions=" + (",".join(wide) or "none"))


def run_matrix(uuid, high, low, trials, profiles, rows, resume):
    deadline = time.monotonic() + 900
    base = reference_table()
    print("macOS FR 100/80 center=106 NSS=3 TX PHY=702 Mbps. No macOS HTTPS reference.")
    print("Cloudflare HTTPS, up to 4 x (20 MB down + 4 MB up) per link. Ctrl+C requests rollback.")
    def record(label, ap, rev, table):
        verify_rules(low)
        connected_table(rev, table)
        result = measure(ap, rev, table, deadline)
        connected_table(rev, table)
        rows.append((label, ap.band, *result))

    def attempt(label, ap, rev, table):
        check(not lab.stop_requested and time.monotonic() < deadline, "Stop or timeout")
        print(f"Testing FR/{label} {ap.band} {ap.freq} MHz, table={len(table)}")
        if nm("-g", "GENERAL.STATE", "device", "show", IFACE).startswith("100 "):
            nm("device", "disconnect", IFACE)
        try:
            associate(profiles[ap], ap, rev)
            record(label, ap, rev, table)
        except LinkError as exc:
            check(lab.country() == PROFILES[rev], "Country changed on failed association")
            print(f"FR/{label} {ap.band} skipped: {exc}")
            rows.append((label, ap.band, "NA", "NA", "NA"))

    if resume:
        spec, metrics = snapshot(high, 0, base)
        print(f"FR/0 reference {spec:#06x} {metrics}. Testing candidates first, FR/0 speeds at end.")
    else:
        record("0-start", high, 0, base)
    changed = False
    try:
        if not resume:
            attempt("0-start", low, 0, base)
        if trials:
            changed = True
            isolate()
            check(lab.inventory(FR0) == base, "FR/0 changed on disconnect")
            verify_inventory(base, base, 0)
            for rev in lab.DFS_REVISIONS:
                check(not lab.stop_requested and time.monotonic() < deadline, "Stop or timeout")
                print(f"Candidate {lab.DFS_REVISIONS.index(rev) + 1}/5 FR/{rev}")
                table = start_candidate(rev, base, low)
                attempt(str(rev), high, rev, table)
                attempt(str(rev), low, rev, table)
                isolate()
                restore_table(base)
            enable(0, base, low)
            attempt("0-end", low, 0, base)
            changed = False
    except lab.ERRORS as exc:
        print("Initial failure before recovery:", lab.failure(exc))
        raise
    finally:
        try:
            original_bss = restore_connection(uuid, high, low, base, isolate_first=changed)
        except lab.ERRORS as exc:
            raise lab.RestoreError("Recovery unconfirmed, reboot GEN 30. " + lab.failure(exc)) from exc
    if trials:
        if original_bss:
            record("0-end", high, 0, base)
        else:
            rows.append(("0-end", high.band, "NA", "NA", "NA"))
    check(all(not speed.startswith("NA") for row in rows for speed in row[-2:]),
          "Incomplete links or HTTPS transfers. See table")


def main():
    args = sys.argv[1:]
    selected = manual_args(args) if args and args[0] in ("--profile", "--profil") else None
    if args in (["--help"], ["-h"]):
        print("mbp143-vht80-live --profile {0,2,5,258,514,770} [--band 5|2.4]")
        print(localize("Essai manuel, 5 GHz par défaut, 5 minutes maximum. Entrée pour revenir à FR/0.",
                       "Manual trial, 5 GHz by default, up to 5 minutes. Enter to return to FR/0."))
        print("Other modes: " + ", ".join(MODES))
        return
    if selected is None and (len(args) != 1 or args[0] not in MODES):
        sys.exit("Use --help. Speed and profile modes can disconnect Wi-Fi.")
    if sys.argv[1] == "--check":
        preflight()
        return
    check(os.geteuid() == 0 and sys.stdin.isatty() and not os.getenv("SSH_CONNECTION"),
          "Run only as root from a local console")
    with open("/run/mbp143-fr3.lock", "a", encoding="ascii") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lab.check_device()
        uuid, high, low = preflight(refresh=True, require_low=selected is None or selected[1] == "2.4")
        for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGTERM, signal.SIGTSTP, signal.SIGQUIT):
            signal.signal(sig, lab.request_stop)
        if selected is not None:
            manual(uuid, high, low, *selected)
            return
        campaign(uuid, high, low, sys.argv[1] != "--control-speed",
                 resume=sys.argv[1] == "--resume-lab-speed")


if __name__ == "__main__":
    try:
        main()
    except lab.ERRORS as exc:
        sys.exit("Stopped: " + lab.failure(exc))
