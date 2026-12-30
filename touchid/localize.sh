#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Generate the same AlphaMask layout as the upstream English artwork.
set -euo pipefail
font=$2
cd "$1"
cat >labels.rs <<'RS'
fn french_label(state: OverlayState) -> AlphaMask {
    match state {
RS
label() {
  local name=$1 width height
  magick -background black -fill white -font "$font" -pointsize 26 "label:$2" -trim +repage -depth 8 "$name.pgm"
  read -r width height < <(magick identify -format '%w %h\n' "$name.pgm")
  magick "$name.pgm" -depth 8 "gray:$name.gray"
  (( width > 0 && width <= 583 && height > 0 && height <= 32 ))
  test "$(wc -c <"$name.gray")" -eq "$((width * height))"
  printf '        OverlayState::%s => AlphaMask { width: %s, height: %s, pixels: include_bytes!("%s.gray") },\n' "$name" "$width" "$height" "$name" >>labels.rs
}
label Enrollment 'Posez et relevez le doigt sur Touch ID'
label Authenticate 'Utilisez Touch ID'
label Approve 'Confirmez avec Touch ID'
label Retry 'Réessayez'
label Success 'Validé'
printf '    }\n}\n' >>labels.rs
