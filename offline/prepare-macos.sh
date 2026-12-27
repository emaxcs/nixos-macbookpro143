#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# MIT License
#
# Copyright (c) 2026 Emaxcs
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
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
