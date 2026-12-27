#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# macOS/Linux preparation, no root required. Never modifies the source.
set -euo pipefail
umask 077
export LC_ALL=C
die() { echo "ERROR: $*" >&2; exit 1; }
source_file=
output=
mac=
reference=false
while (($#)); do
  case $1 in
    --source) (($# >= 2)) || die "--source needs a local file"; source_file=$2; shift ;;
    --reference) reference=true ;;
    --output) (($# >= 2)) || die "--output needs a file"; output=$2; shift ;;
    --mac) (($# >= 2)) || die "--mac needs the actual hardware address"; mac=$2; shift ;;
    --help) echo "prepare-nvram.sh (--source FILE | --reference) --output FILE [--mac ACTUAL_MAC]"; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
  shift
done
[[ -n $output && ! -e $output && ! -L $output ]] || die "choose a new output file"
[[ -d $(dirname -- "$output") ]] || die "output directory missing"
if $reference; then
  [[ -z $source_file ]] || die "choose one source"
else
  [[ -f $source_file && -s $source_file ]] || die "provide your own matching board file"
fi
if [[ -z $mac ]]; then
  [[ $(uname -s) == Darwin ]] || die "provide the actual hardware MAC from macOS"
  [[ $(sysctl -n hw.model) == MacBookPro14,3 ]] || die "model mismatch; verify your hardware manually"
  mac=$(LC_ALL=C networksetup -listallhardwareports | awk '/^Hardware Port: (Wi-Fi|AirPort)$/{w=1; next} w && /^Ethernet Address: / {print $3; exit}')
fi
mac=$(printf '%s' "$mac" | tr '[:upper:]' '[:lower:]')
[[ $mac =~ ^[0-9a-f][048c](:[0-9a-f]{2}){5}$ && $mac != 00:90:4c:* &&
   $mac != 00:00:00:00:00:00 ]] || die "not a valid globally administered hardware MAC"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/mbp-nvram.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
if $reference; then
  echo "WARNING: community 3-antenna board dump, not hardware-certified; local use only."
  url=https://raw.githubusercontent.com/nohzafk/omarchy-macbookpro-t1/8e479f0af82d16f47de811bef6e1a5cfd7d8c5f8/firmware/brcmfmac43602-pcie.txt
  curl --fail --location --silent --show-error --proto '=https' --proto-redir '=https' --max-time 60 "$url" -o "$tmp/reference"
  expected=b109f3e6663b0e888c2559e36f7e0109f2a3a6b9765786d11f849f16d4b32d06
  if command -v shasum >/dev/null; then actual=$(shasum -a 256 "$tmp/reference"); else actual=$(sha256sum "$tmp/reference"); fi
  [[ ${actual%% *} == "$expected" ]] || die "reference hash mismatch"
  source_file=$tmp/reference
fi
# Require exact PCI identity and exactly one MAC; preserve all RF settings.
[[ $(awk -F= '/^vendid=/{gsub(/\r/,"",$2); print tolower($2)}' "$source_file") == 0x14e4 &&
   $(awk -F= '/^devid=/{gsub(/\r/,"",$2); print tolower($2)}' "$source_file") == 0x43ba ]] ||
   die "NVRAM vendor/device mismatch"
[[ $(grep -c '^macaddr=' "$source_file") == 1 ]] || die "expected exactly one MAC entry"
awk -v mac="$mac" '{sub(/\r$/,"")} /^macaddr=/{print "macaddr=" mac; next} {print}' "$source_file" > "$tmp/prepared"
umask 077
(set -o noclobber; cat "$tmp/prepared" > "$output")
echo "Private NVRAM prepared. Keep it on your USB, never commit it."
