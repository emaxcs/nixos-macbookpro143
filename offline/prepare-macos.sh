#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# macOS Bash 3.2. Verify both checksums before creating any private file.
set -euo pipefail
umask 077
export LC_ALL=C
die() { echo "$*" >&2; exit 1; }
if [[ ${1:-} == --help ]]; then
  echo 'bash prepare-macos.sh [--reference | --source /path/to/board.txt]'
  exit 0
fi
[[ $(uname -s) == Darwin && $(sysctl -n hw.model) == MacBookPro14,3 ]] || die 'Expected macOS on MacBookPro14,3.'
[[ $# == 0 || ( $# == 1 && $1 == --reference ) || ( $# == 2 && $1 == --source ) ]] || die 'See --help.'
[[ ! -e mbp143 && ! -L mbp143 ]] || die 'Use a new folder. Existing mbp143 left untouched.'
base=https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.0
tmp=$(mktemp -d ./mbp143.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
for item in SHA256SUMS mbp143-offline-wifi.zip; do
  curl -fsSL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' "$base/$item" -o "$tmp/$item"
done
(
  cd "$tmp"
  grep -E '^[0-9a-f]{64}  mbp143-offline-wifi\.zip$' SHA256SUMS | shasum -a 256 -c -
  unzip -q mbp143-offline-wifi.zip -d kit
  cd kit
  shasum -a 256 -c SHA256SUMS
)
if (( $# )); then
  bash "$tmp/kit/prepare-nvram.sh" "$@" --output "$tmp/kit/wifi-nvram.txt"
fi
mv "$tmp/kit" mbp143
echo 'Copy mbp143 to the data USB drive. Keep any wifi-nvram.txt private.'
