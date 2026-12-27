"""Summarize one boot of short-monotonic journals without emitting identifiers."""
import argparse
import json
import re
import sys
from contextlib import ExitStack

CONNECTED = re.compile(r"CTRL-EVENT-CONNECTED - Connection to ((?:[0-9a-f]{2}:){5}[0-9a-f]{2})\b", re.I)
STAMP = re.compile(r"^\[\s*(\d+\.\d+)\]")


def summarize(lines):
    events = []
    for line in lines:
        stamp = STAMP.match(line)
        if stamp:
            events.append((float(stamp[1]), line))
    if not events:
        raise ValueError("expected journalctl -o short-monotonic")
    phases = []
    last_bss = None
    sleeping = False
    deferred = []

    def phase(name, start):
        return dict(phase=name, start_s=start, connections=0, changed_bss=None,
                    first_connection_s=None, disconnects=0, local_reason3=0, assoc_status16=0,
                    wnm_imminent=0, tx_btm_refused=0, query_timeouts=0,
                    bss_changes=0, transition_reason12=0, firmware_loads=0,
                    fem_restored=0, fem_already_set=0, fem_failed=0,
                    reconnect_s=[], pending_disconnect=False)

    p = phase("boot", 0)
    phases.append(p)
    lost = None
    def driver_event(phase, line):
        if "brcmf_c_preinit_dcmds: Firmware: BCM43602" in line:
            phase["firmware_loads"] += 1
        if "mbp143-fem: restored" in line:
            phase["fem_restored"] += 1
        if "mbp143-fem: already set" in line:
            phase["fem_already_set"] += 1
        if "mbp143-fem: readback failed" in line or "mbp143-fem: unavailable" in line:
            phase["fem_failed"] += 1

    for t, line in sorted(events, key=lambda event: event[0]):
        if "PM: suspend entry" in line:
            sleeping = True
            deferred.clear()
        if "PM: suspend exit" in line:
            p = phase("resume", t)
            phases.append(p)
            # PCI probe can finish before the kernel prints "PM: suspend exit".
            for record in deferred:
                driver_event(p, record)
            deferred.clear()
            lost = None
            sleeping = False
        if sleeping:
            if "brcmf_c_preinit_dcmds:" in line or "mbp143-fem:" in line:
                deferred.append(line)
            continue
        driver_event(p, line)
        match = CONNECTED.search(line)
        if match:
            bss = match[1].lower()
            if not p["connections"]:
                p["first_connection_s"] = round(t - p["start_s"], 3)
                if last_bss:
                    p["changed_bss"] = bss != last_bss
            if last_bss and bss != last_bss:
                p["bss_changes"] += 1
            last_bss = bss
            p["connections"] += 1
            if lost is not None:
                p["reconnect_s"].append(round(t - lost, 2))
                lost = None
                p["pending_disconnect"] = False
        if "CTRL-EVENT-DISCONNECTED" in line:
            p["disconnects"] += 1
            if re.search(r"\breason=12\b", line):
                p["transition_reason12"] += 1
            if re.search(r"\breason=3\b", line) and "locally_generated=1" in line:
                p["local_reason3"] += 1
            if lost is None:
                lost = t
                p["pending_disconnect"] = True
        if "CTRL-EVENT-ASSOC-REJECT" in line and re.search(r"\bstatus_code=16\b", line):
            p["assoc_status16"] += 1
        if "WNM: Disassociation Imminent" in line:
            p["wnm_imminent"] += 1
        if re.search(r"brcmf_p2p_send_action_frame: Unknown Frame: category 0xa, action 0x8\b", line):
            p["tx_btm_refused"] += 1
        if "brcmf_msgbuf_query_dcmd" in line and "timeout" in line.lower():
            p["query_timeouts"] += 1
    return phases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="*")
    args = parser.parse_args()
    with ExitStack() as stack:
        files = [stack.enter_context(open(path, errors="replace")) for path in args.logs]
        try:
            print(json.dumps(summarize(line for f in files or [sys.stdin] for line in f), indent=2))
        except ValueError as exc:
            parser.error(str(exc))
