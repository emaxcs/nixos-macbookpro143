#!/usr/bin/env bash
# Shared by Nix and Kbuild. Work in a new directory, never in the kernel tree.
set -euo pipefail
kbuild=$1 linux=$2 patches=$3 variant=$4
shift 4
helper=$(realpath "$(dirname "$0")/fem.sh")
grep -qx CONFIG_BRCMFMAC=m "$kbuild/.config" || { echo "Require modular brcmfmac" >&2; exit 1; }
grep -qx CONFIG_BRCMFMAC_PCIE=y "$kbuild/.config" || { echo "Require brcmfmac PCIe" >&2; exit 1; }
tar -xf "$linux" --strip-components=6 --wildcards '*/drivers/net/wireless/broadcom/brcm80211/*'
cd brcmfmac
cp "$patches/mbp143-btm.h" .
patch --batch --forward --fuzz=0 -p1 < "$patches/brcmfmac-btm.patch"
case "$variant" in
  btm) ;; # No FEM backport. Never remove native kernel behavior.
  fem|fem-diag)
    bash "$helper" "$patches"
    if [[ $variant == fem-diag ]]; then
      grep -qx '6\.18\.70' "$kbuild/include/config/kernel.release" || {
        echo 'VHT80 diagnostic requires Linux 6.18.70' >&2; exit 1;
      }
      patch --batch --forward --fuzz=0 -p1 < "$patches/brcmfmac-vht80-diag.patch"
    fi ;;
  *) echo 'Unknown Wi-Fi build variant' >&2; exit 2 ;;
esac
if [[ ${MBP143_PREPARE_ONLY:-0} == 1 ]]; then exit 0; fi
make -C "$kbuild" M="$PWD" "$@" KCFLAGS=-Werror modules
test "$(modinfo -F name brcmfmac.ko)" = brcmfmac
grep -aq 'MacBookPro14,3' brcmfmac.ko
