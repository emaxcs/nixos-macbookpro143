#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Read-only NixOS output inspection. Never call modprobe without --show-depends.
set -euo pipefail
[[ $# == 3 ]] || { echo "Usage: verify-system.sh BASE CANDIDATE probe|display|biometric" >&2; exit 2; }
base=$1
sys=$2
stage=$3
u=$sys/etc/systemd/system
tree=$sys/kernel-modules
rel=6.18.70
[[ -d $base/etc/pam.d && -d $u && -x $sys/sw/bin/mbp143-touchid-probe ]]
diff -qr "$base/etc/pam.d" "$sys/etc/pam.d" >/dev/null || { echo "PAM changed" >&2; exit 1; }
for module in snd_hda_codec_cs8409 thunderbolt brcmfmac; do
  before=$(modinfo -b "$base/kernel-modules" -k "$rel" -n "$module")
  after=$(modinfo -b "$tree" -k "$rel" -n "$module")
  [[ $after == */updates/* ]]
  cmp -s "$before" "$after" || { echo "$module changed" >&2; exit 1; }
done
case $stage in
  probe)
    [[ ! -e $u/t1-touchbar-hw.service && ! -e $u/fprintd.service ]]
    for module in apple_ibridge apple_touchbar; do
      [[ $(modinfo -b "$tree" -k "$rel" -n "$module") == */updates/* ]]
    done ;;
  display|biometric)
    [[ -e $u/t1-touchbar-hw.service ]]
    for module in t1_cfgsel apple_t1_ncm appletbdrm uvcvideo; do
      file=$(modinfo -b "$tree" -k "$rel" -n "$module")
      [[ $file == */updates/* && -s ${file%.xz}.cer && $(modinfo -F vermagic "$file") == "$rel "* ]]
    done
    order=$(modprobe --show-depends -C "$sys/etc/modprobe.d" -S "$rel" -d "$tree" xhci_pci)
    [[ $order == *t1_cfgsel.ko*xhci-pci.ko* ]]
    if [[ $stage == biometric ]]; then
      [[ -e $u/nftables.service && -e $u/fprintd.service && ! -e $u/t1bridge-import.service ]]
      grep -qx 'ConditionPathExists=/run/t1-lab-approved' "$u"/fprintd.service.d/*.conf
      for socket in t1-touchid-auth.socket t1bridge-fingerprint.socket; do
        grep -qx SocketMode=0600 "$u/$socket"
        [[ ! -e $u/sockets.target.wants/$socket ]]
      done
    else
      [[ ! -e $u/fprintd.service && ! -e $u/t1-touchid-auth.socket ]]
    fi ;;
  *) exit 2 ;;
esac
echo "$stage verified offline (module selection, PAM, units only)"
