#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Read-only metadata and boot-file comparison for the reference machine.
set -euo pipefail
export PATH=/run/current-system/sw/bin
fail() { echo "$1" >&2; exit 1; }
[[ $# == 1 && $1 =~ ^/nix/store/[a-z0-9]{32}-nixos-system-[a-zA-Z0-9.+_-]+$ ]] || fail 'Expected candidate store path'
[[ $(cat /sys/class/dmi/id/product_name) == MacBookPro14,3 ]] || fail 'Wrong model'
[[ $(findmnt -no FSTYPE --mountpoint /boot) == vfat && -r /boot/EFI ]] || fail 'EFI inaccessible'
[[ -s /boot/EFI/APPLE/EMBEDDEDOS/combined.memboot ]] || fail 'Apple firmware unavailable'
fdr=/boot/EFI/APPLE/EMBEDDEDOS/FDRData
if [[ -f $fdr && -s $fdr && ! -L $fdr ]]; then
  echo 'FDRData present, contents not inspected'
else
  echo 'FDRData unavailable on /boot. No biometric trial.'
fi
profiles=/nix/var/nix/profiles
[[ -d $profiles/system-7-link ]] || fail 'GEN 7 profile unavailable'
for sys in /run/current-system /run/booted-system "$profiles/system"; do
  [[ $sys -ef $profiles/system-11-link ]] || fail 'Expected GEN 11'
done
for gen in 10 11; do
  for item in kernel initrd; do
    src=$(realpath -e "$profiles/system-$gen-link/$item")
    target=/boot/EFI/nixos/$(basename "$(dirname "$src")")-$(basename "$src").efi
    cmp -s "$src" "$target" || fail "GEN $gen $item missing or different"
  done
  echo "GEN $gen boot files verified"
done
[[ $1/kernel -ef /run/current-system/kernel ]] || fail 'Kernel changed, recalculate space'
free=$(df -B1 --output=avail /boot | tail -1)
size=$(stat -Lc %s "$1/initrd")
echo "Free bytes $free, initrd bytes $size"
((free > size + 2097152)) || fail 'Less than 2 MiB headroom without pruning'
echo 'Preliminary space check only. No installation performed.'
