#!/usr/bin/env python3
"""Adjust context only in Davidjo's GPL CS8409 header patch for kernel 7.3/7.4.
Fail closed when the expected patch layout changes. No dropped/rejected hunks.
"""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("series", choices=("7.3", "7.4"))
parser.add_argument("patch", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
text = args.patch.read_text()

def replace_once(old, new):
    global text
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected upstream patch context: {old!r}")
    text = text.replace(old, new, 1)

replace_once("@@ -19,198 +19,204 @@", "@@ -19,199 +19,205 @@")
replace_once(' #include "../generic.h"\n', ' #include "../generic.h"\n #include "../side-codecs/hda_component.h"\n')
new_context = " \tunsigned int speaker_muted:1;\n"
extra = 1
if args.series == "7.4":
    new_context += " \tunsigned int delay_jack_detect:1;\n"
    extra += 1
count = 152 if "@@ -342,6 +368,152 @@" in text else 147
replace_once(f"@@ -342,6 +368,{count} @@", f"@@ -342,{6+extra} +368,{count+extra} @@")
replace_once(" \tunsigned int build_ctrl_done:1;\n", " \tunsigned int build_ctrl_done:1;\n" + new_context)
args.output.write_text(text)
