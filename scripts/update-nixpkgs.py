#!/usr/bin/env python3
"""Replace the exact nixpkgs pin; Nix must regenerate the lock afterwards."""
import re
import sys
from pathlib import Path

if len(sys.argv) != 2 or not re.fullmatch(r"[a-f0-9]{40}", sys.argv[1]):
    sys.exit("Expected exact 40-character nixpkgs commit")
p = Path("flake.nix")
text, count = re.subn(
    r'(nixpkgs\.url = "github:NixOS/nixpkgs/)[a-f0-9]{40}(")',
    lambda m: m[1] + sys.argv[1] + m[2], p.read_text()
)
if count != 1:
    sys.exit("Expected exactly one nixpkgs pin")
p.write_text(text)
