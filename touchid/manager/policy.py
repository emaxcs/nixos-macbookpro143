# SPDX-License-Identifier: GPL-2.0-or-later
import re
from pathlib import Path

SERVICES = ("sudo", "polkit-1", "login", "gdm-password", "gdm-fingerprint",
            "sddm", "kde", "kscreenlocker", "swaylock", "i3lock")
FINGERS = tuple(f"{side}-{digit}" for side in ("left", "right")
                for digit in ("thumb", "index-finger", "middle-finger",
                              "ring-finger", "little-finger"))


def state(service, root=Path("/etc/pam.d")):
    try:
        lines = (root / service).read_text().splitlines()
    except FileNotFoundError:
        return "missing"
    except (OSError, UnicodeError):
        return "unknown"
    result = "absent"
    for line in lines:
        rule = line.partition("#")[0].strip()
        if re.match(r"^(@include|-?auth\s+(include|substack))\s", rule):
            result = "unknown"
        if re.match(r"^-?auth\s+", rule):
            module = re.sub(r"^-?auth\s+(\[[^]]+\]|\S+)\s+", "", rule)
            if module and Path(module.split()[0]).name == "pam_fprintd.so":
                return "direct"
    return result
