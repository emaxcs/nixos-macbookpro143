#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# MacBookPro14,3 Linux project — licensing scope / périmètre des licences
#
# MIT applies to original project files unless indicated otherwise.
# La licence MIT couvre les fichiers originaux du projet sauf indication contraire.
#
# ISC — brcmfmac patches, BTM and FEM helpers and their tests (LICENSES/ISC.txt).
# GPL-2.0-only — T1, CS8409 and Thunderbolt patches and SXFP kernel helper.
# GPL-2.0-or-later — Touch ID Manager (touchid/manager/) and tests/test_touchid_policy.py.
# GPL-2.0-or-later — scripts/adapt-cs8409-jack.py.
# GPLv2 text / Texte GPLv2 — LICENSES/GPL-2.0-or-later.txt.
# See LICENSES.md for attribution and full scope. Upstream notices remain in force.
# Voir LICENSES.md pour les attributions. Les licences amont restent applicables.
# External firmware is not distributed in the project archives or covered by MIT.
# Les archives du projet ne distribuent aucun firmware. MIT ne couvre pas les firmwares externes.
#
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
  echo 'bash prepare-macos.sh [--firmware] [--reference | --source /path/to/board.txt]'
  exit 0
fi
[[ $(uname -s) == Darwin && $(sysctl -n hw.model) == MacBookPro14,3 ]] || die 'Expected macOS on MacBookPro14,3.'
firmware=false
if [[ ${1:-} == --firmware ]]; then firmware=true; shift; fi
[[ $# == 0 || ( $# == 1 && $1 == --reference ) || ( $# == 2 && $1 == --source ) ]] || die 'See --help.'
[[ ! -e mbp143 && ! -L mbp143 ]] || die 'Use a new folder. Existing mbp143 left untouched.'
base=https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1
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
  if $firmware; then
    upstream=https://gitlab.com/kernel-firmware/linux-firmware/-/raw/20250627
    mkdir firmware
    for file in LICENCE.broadcom_bcm43xx brcm/brcmfmac43602-pcie.bin; do
      curl -fsSL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' "$upstream/$file" -o "firmware/${file##*/}"
    done
    cat >> SHA256SUMS <<'SUMS'
b16056fc91b82a0e3e8de8f86c2dac98201aa9dc3cbd33e8d38f1b087fcec30d  firmware/LICENCE.broadcom_bcm43xx
bf4cfc23ee952a3d82ef33a0f5f87853201c98f1bed034876a910f354f37862d  firmware/brcmfmac43602-pcie.bin
SUMS
    shasum -a 256 -c SHA256SUMS
    echo 'Read firmware/LICENCE.broadcom_bcm43xx before use. Keep the prepared kit private.'
  fi
)
if (( $# )); then
  bash "$tmp/kit/prepare-nvram.sh" "$@" --output "$tmp/kit/wifi-nvram.txt"
fi
mv "$tmp/kit" mbp143
echo 'Copy mbp143 to the data USB drive. Keep any wifi-nvram.txt private.'
