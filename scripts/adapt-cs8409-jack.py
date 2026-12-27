#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Linked-list insertion adapted from Linux HDA jack.c,
# Copyright (c) 2011 Takashi Iwai <tiwai@suse.de>.
"""Port the upstream Apple codec's copied HDA jack helpers to linked lists.

The selected Linux sources use jacktbl/head, jacktbl_last/tail and
jacktbl_used, and free individual entries during jack-table cleanup.
Preserve Apple's custom unsolicited-event behavior; do not call the generic
detect-enable function (which sends unwanted verbs).
This is a compilation candidate, not a physical audio validation.
"""
import sys
from pathlib import Path


def adapt(text: str) -> str:
    def replace(old: str, new: str, count: int) -> None:
        nonlocal text
        if text.count(old) != count:
            raise ValueError(f"Unexpected jack helper context: {old}")
        text = text.replace(old, new)

    replace("codec->jacktbl.list", "codec->jacktbl", 2)
    replace("i < codec->jacktbl.used; i++, jack++", "jack; i++, jack = jack->next", 2)
    replace("jack = snd_array_new(&codec->jacktbl);",
            "jack = kzalloc(sizeof(*jack), GFP_KERNEL);", 1)
    replace("jack->jack_dirty = 1;\n        if (existing_nid_jack) {",
            """jack->jack_dirty = 1;
        if (!codec->jacktbl)
                codec->jacktbl = jack;
        else
                codec->jacktbl_last->next = jack;
        codec->jacktbl_last = jack;
        codec->jacktbl_used++;
        if (existing_nid_jack) {""", 1)
    if "codec->jacktbl.used" not in text:
        raise ValueError("Missing used counter")
    text = text.replace("codec->jacktbl.used", "codec->jacktbl_used")
    if "codec->jacktbl." in text or "&codec->jacktbl" in text:
        raise ValueError("Unexpected array access remains")
    return "#include <linux/slab.h>\n" + text


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: adapt-cs8409-jack.py <header>")
    path = Path(sys.argv[1])
    path.write_text(adapt(path.read_text()))
