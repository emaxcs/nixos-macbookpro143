#!/usr/bin/env bash
# Shared by Nix and Kbuild. Work in a new directory, never in the kernel tree.
set -euo pipefail
kbuild=$1 linux=$2 patches=$3 variant=$4
shift 4
grep -qx CONFIG_BRCMFMAC=m "$kbuild/.config" || { echo "Require modular brcmfmac" >&2; exit 1; }
grep -qx CONFIG_BRCMFMAC_PCIE=y "$kbuild/.config" || { echo "Require brcmfmac PCIe" >&2; exit 1; }
tar -xf "$linux" --strip-components=6 --wildcards '*/drivers/net/wireless/broadcom/brcm80211/*'
cd brcmfmac
for part in btm fem; do
  cp "$patches/mbp143-$part.h" .
  patch --batch --forward --fuzz=0 -p1 < "$patches/brcmfmac-$part.patch"
  [[ $part != "$variant" ]] || break
done
if [[ ${MBP143_PREPARE_ONLY:-0} == 1 ]]; then exit 0; fi
make -C "$kbuild" M="$PWD" "$@" KCFLAGS=-Werror modules
test "$(modinfo -F name brcmfmac.ko)" = brcmfmac
grep -aq 'MacBookPro14,3' brcmfmac.ko
if [[ $variant == fem ]]; then grep -aq 'mbp143-fem: restored' brcmfmac.ko; fi
