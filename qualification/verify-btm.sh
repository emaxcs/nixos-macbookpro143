#!/usr/bin/env bash
# Read-only. Compare with the booted GEN 8 control before installation.
set -euo pipefail
candidate=$(realpath -e "${1:?supply candidate system}")
base=$(realpath -e /run/booted-system)
version=$(uname -r)
[[ $version == 6.18.70 && $(< /sys/module/module/parameters/sig_enforce) == N ]]
bash "$(dirname "$0")/verify-gen8.sh" "$candidate"
for part in etc sw firmware; do
  [[ $(realpath -e "$base/$part") == "$(realpath -e "$candidate/$part")" ]]
done
module() { modinfo -b "$1/kernel-modules" -k "$version" -n "$2"; }
for name in apple_ibridge apple_touchbar snd_hda_codec_cs8409 thunderbolt acpi_call brcmutil cfg80211; do
  cmp "$(module "$base" "$name")" "$(module "$candidate" "$name")"
done
stock=$(module "$base" brcmfmac)
testfile=$(module "$candidate" brcmfmac)
[[ $stock == */kernel/* && $testfile == */updates/brcmfmac.ko.xz ]]
[[ $(realpath "$testfile") == /nix/store/*-mbp143-brcmfmac-btm-6.18.70/* ]]
cmp "$stock" "$candidate/kernel-modules/${stock#*kernel-modules/}"
for field in vermagic depends alias; do
  diff -u <(modinfo -F "$field" "$stock" | sort) <(modinfo -F "$field" "$testfile" | sort)
done
alias=$(< /sys/bus/pci/devices/0000:03:00.0/modalias)
[[ $alias == pci:v000014E4d000043BA* ]]
for request in brcmfmac "$alias"; do
  deps=$(modprobe -C "$candidate/etc/modprobe.d" -d "$candidate/kernel-modules" \
    -S "$version" --show-depends "$request")
  grep -Fq "insmod $testfile " <<< "$deps"
done
echo "BCM43602 name and PCI alias resolve to $testfile"
