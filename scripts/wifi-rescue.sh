#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Runtime-only rescue for the official NixOS live image or first boot.
# No Nix builds, network downloads, disk writes, or credentials.
set -euo pipefail
die() { echo "ERROR: $*" >&2; exit 1; }
bundle=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
nvram=
country=
use_bundle=false
while (($#)); do
  case $1 in
    --nvram) (($# >= 2)) || die "--nvram needs a local file"; nvram=$2; shift ;;
    --firmware) use_bundle=true ;;
    --country) (($# >= 2)) || die "--country requires ISO alpha-2"; country=$2; shift ;;
    --help) echo "Usage: sudo bash wifi-rescue.sh [--firmware] [--nvram FILE] [--country FR]"; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
  shift
done
if [[ -n $country ]]; then [[ $country =~ ^[A-Z]{2}$ ]] || die "use actual ISO alpha-2 country"; fi
[[ $(id -u) == 0 ]] || die "run as root on the MacBook"
[[ $(cat /sys/class/dmi/id/product_name 2>/dev/null) == MacBookPro14,3 ]] ||
  die "only MacBookPro14,3 is supported"
case $(uname -r) in
  6.12.*|6.18.*|7.3.*|7.4.*|7.4) ;;
  *) die "kernel series not audited for FWSUP bit 13; see repository" ;;
esac
devices=()
for d in /sys/bus/pci/devices/*; do
  [[ -r $d/vendor && -r $d/device ]] || continue
  if [[ $(cat "$d/vendor") == 0x14e4 && $(cat "$d/device") == 0x43ba ]]; then
    devices+=("$d")
  fi
done
[[ ${#devices[@]} == 1 ]] || die "expected exactly one Broadcom 14e4:43ba PCI device"
device=${devices[0]}
# Reject additional bound Broadcom PCI devices before unloading the driver.
for d in /sys/bus/pci/drivers/brcmfmac/*:*; do
  [[ -L $d ]] || continue
  [[ $(readlink -f "$d") == "$(readlink -f "$device")" ]] ||
    die "another PCI wireless device uses brcmfmac"
done
modinfo -p brcmfmac | grep -q '^feature_disable:' ||
  die "kernel does not expose the expected feature_disable option"
if [[ -n $nvram ]]; then
  [[ -f $nvram && -s $nvram ]] || die "local board NVRAM file missing"
  # Do not infer identity or manufacture RF calibration data.
  mac=$(awk -F= '/^macaddr=/{gsub(/\r/,"",$2); print tolower($2)}' "$nvram")
  [[ $mac =~ ^[0-9a-f][048c](:[0-9a-f]{2}){5}$ ]] || die "NVRAM needs one actual MAC address"
  [[ $mac != 00:90:4c:* && $mac != 00:00:00:00:00:00 &&
     $mac != ff:ff:ff:ff:ff:ff ]] || die "refusing placeholder MAC in NVRAM"
  [[ $(awk -F= '/^vendid=/{gsub(/\r/,"",$2); print tolower($2)}' "$nvram") == 0x14e4 ]] || die "NVRAM vendor mismatch"
  [[ $(awk -F= '/^devid=/{gsub(/\r/,"",$2); print tolower($2)}' "$nvram") == 0x43ba ]] ||
    die "NVRAM device ID does not match BCM43602"
fi
fwparam=/sys/module/firmware_class/parameters/path
tmp=
oldpath=
path_changed=false
reloaded=false
success=false
radio_restore=false
# Invoked by the EXIT trap below (ShellCheck does not resolve it).
# shellcheck disable=SC2329
cleanup() {
  if $path_changed; then
    # Kernel treats a newline as part of the firmware search path.
    if [[ -n $oldpath ]]; then
      printf '%s' "$oldpath" > "$fwparam" || echo "WARNING: firmware path restore failed; reboot" >&2
    else
      printf '\0' > "$fwparam" || echo "WARNING: firmware path restore failed; reboot" >&2
    fi
  fi
  if $reloaded && ! $success; then
    modprobe -r brcmfmac_wcc 2>/dev/null || true
    modprobe -r brcmfmac 2>/dev/null || true
    modprobe brcmfmac 2>/dev/null || true
  fi
  if $radio_restore; then nmcli radio wifi on || echo "WARNING: re-enable Wi-Fi in the desktop" >&2; fi
  if [[ -n $tmp ]]; then rm -rf -- "$tmp"; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if $use_bundle || [[ -n $nvram ]]; then
  [[ -w $fwparam ]] || die "firmware_class path not writable"
  if $use_bundle; then
    (cd "$bundle" && echo 'bf4cfc23ee952a3d82ef33a0f5f87853201c98f1bed034876a910f354f37862d  firmware/brcmfmac43602-pcie.bin' | sha256sum -c -) ||
      die "Prepare on macOS with --firmware first"
  fi
  oldpath=$(cat "$fwparam")
  tmp=$(mktemp -d /run/mbp143-wifi.XXXXXX)
  mkdir "$tmp/brcm"
  # Preserve other entries in NixOS's current firmware search path while probing.
  if [[ -n $oldpath && -d $oldpath ]]; then
    for f in "$oldpath"/*; do
      [[ -e $f ]] || continue
      [[ ${f##*/} == brcm ]] || ln -s "$f" "$tmp/${f##*/}"
    done
    for f in "$oldpath"/brcm/*; do
      [[ -e $f ]] || continue
      ln -s "$f" "$tmp/brcm/${f##*/}"
    done
  fi
  name=brcmfmac43602-pcie
  board='Apple Inc.-MacBookPro14,3'
  if $use_bundle; then
    for suffix in .bin ".$board.bin"; do
      rm -f -- "$tmp/brcm/$name$suffix"
      install -m644 "$bundle/firmware/$name.bin" "$tmp/brcm/$name$suffix"
    done
  fi
  if [[ -n $nvram ]]; then
    for suffix in .txt ".$board.txt"; do
      rm -f -- "$tmp/brcm/$name$suffix"
      install -m600 "$nvram" "$tmp/brcm/$name$suffix"
    done
  fi
  printf '%s' "$tmp" > "$fwparam"
  path_changed=true
fi
# Do not leave NetworkManager holding the wireless interface during reload.
if command -v nmcli >/dev/null && [[ $(LC_ALL=C nmcli radio wifi 2>/dev/null || true) == enabled ]]; then
  radio_restore=true
  nmcli radio wifi off
fi
echo "Reloading BCM43602 with host-side WPA authentication; Wi-Fi will disconnect."
reloaded=true
if [[ -d /sys/module/brcmfmac_wcc ]]; then modprobe -r brcmfmac_wcc; fi
if [[ -d /sys/module/brcmfmac ]]; then modprobe -r brcmfmac; fi
if [[ -n $country ]]; then
  if command -v iw >/dev/null; then
    # cfg80211 may have been auto-unloaded with brcmfmac.
    modprobe cfg80211
    iw reg set "$country" || die "kernel rejected regulatory request"
  else
    # The official image may not include iw. Set the module parameter
    # without external binaries; never force removal of a busy module.
    modinfo -p cfg80211 | grep -q '^ieee80211_regdom:' || die "cfg80211 country parameter unavailable"
    if [[ -d /sys/module/cfg80211 ]]; then
      modprobe -r cfg80211 || die "cfg80211 busy; boot the ISO with cfg80211.ieee80211_regdom=$country"
    fi
    modprobe cfg80211 "ieee80211_regdom=$country"
  fi
fi
modprobe brcmfmac feature_disable=0x2000
if [[ -n $country ]] && command -v iw >/dev/null; then
  iw reg set "$country"
fi
for ((i=0;i<30;i++)); do
  for iface in "$device"/net/*; do
    [[ -e $iface ]] || continue
    success=true
    echo "Wireless interface detected. Connect via the normal NixOS Wi-Fi menu."
    echo "This is not a connectivity test. After reboot, rerun USB rescue if needed."
    exit 0
  done
  sleep 1
done
die "wireless interface did not appear; reboot to restore original driver state"
