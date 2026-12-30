#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -eu
dest=$1/crates/t1-touchbar/src
grep -q '^const fn state_label(' "$dest/touch_id_overlay.rs"
sed -i 's/^const fn state_label(/fn state_label(/; /fn state_label(state: OverlayState) -> AlphaMask {/a\    if french() { return french_label(state); }' "$dest/touch_id_overlay.rs"
cp "$2"/*.gray "$dest/"
cat "$2/language.rs" "$2/labels.rs" >>"$dest/touch_id_overlay.rs"
