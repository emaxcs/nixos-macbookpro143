"""Summarize one kernel boot from stdin. Never echo journal content."""
import json
import re
import sys


def cycles(lines):
    current = None
    removed = set()
    reinitialized = set()
    for line in lines:
        entry = re.search(r"PM: suspend entry \((deep|s2idle|shallow)\)", line)
        if entry:
            if current:
                yield current
            removed.clear()
            reinitialized.clear()
            current = dict(mode=entry[1], exited=False, pci_d3cold_errors=0,
                           sxfp_completed=0, sxfp_failed=0, sxfp_skipped=0,
                           thunderbolt_read_shutdowns=0, thunderbolt_write_shutdowns=0,
                           thunderbolt_resume_giveups=0, xhci_double_disables=0,
                           usb_1_3_reset_seen=False, touchbar_suspend_seen=False,
                           external_xhci_removed=0, external_xhci_reinitialized=0,
                           touchbar_resume_seen=False,
                           wifi_firmware_seen=False, wifi_timeouts=0, oops=False)
        if current is None:
            continue
        if "PM: suspend exit" in line:
            current["exited"] = True
        sxfp = re.search(r"\bthunderbolt \S+: SXFP (completed|failed|skipped)\b", line)
        if sxfp:
            current[f"sxfp_{sxfp[1]}"] += 1
        if "Unable to change power state from D3cold to D0" in line:
            current["pci_d3cold_errors"] += 1
        # Count the error itself, not the WARNING, RIP and trace that follow.
        shutdown = re.search(r"\btb_cfg_(read|write):\s+-108\s*$", line)
        if shutdown:
            current[f"thunderbolt_{shutdown[1]}_shutdowns"] += 1
        if re.search(r"\bthunderbolt \S+: not ready \d+ms after resume; giving up", line):
            current["thunderbolt_resume_giveups"] += 1
        if re.search(r"\busb 1-3: reset \S+ USB device\b", line):
            current["usb_1_3_reset_seen"] = True
        if re.search(r"\bxhci_hcd \S+: disabling already-disabled device\b", line):
            current["xhci_double_disables"] += 1
        if "tb: Touchbar suspended." in line:
            current["touchbar_suspend_seen"] = True
        controller = re.search(r"xhci_hcd 0000:(07|7d):00\.0: remove,", line)
        if controller:
            removed.add(controller[1])
            current["external_xhci_removed"] = len(removed)
        reset = re.search(r"xhci_hcd 0000:(07|7d):00\.0: xHC error in resume, USBSTS 0x[0-9a-fA-F]+, Reinit\b", line)
        if reset:
            reinitialized.add(reset[1])
            current["external_xhci_reinitialized"] = len(reinitialized)
        if "tb: Touchbar resumed." in line:
            current["touchbar_resume_seen"] = True
        if "brcmf_c_preinit_dcmds: Firmware: BCM43602" in line:
            current["wifi_firmware_seen"] = True
        if "brcmf_msgbuf_query_dcmd: Timeout" in line:
            current["wifi_timeouts"] += 1
        if "Oops:" in line or "kernel BUG at" in line:
            current["oops"] = True
    if current:
        yield current


if __name__ == "__main__":
    report = list(cycles(sys.stdin))
    print(json.dumps(report, indent=2))
    sys.exit(0 if report else 1)
