#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
export LC_ALL=C
esp=$1
vars=/sys/firmware/efi/efivars
skip() { echo "$1"; exit 0; }
[[ -d $vars && $(findmnt -nM "$esp" -o FSTYPE) == vfat ]] || skip "No mounted FAT ESP"
[[ -s $esp/EFI/systemd/systemd-bootx64.efi ]] || skip "No systemd-boot image"
uuid=$(findmnt -nM "$esp" -o PARTUUID)
[[ $uuid =~ ^[0-9A-Fa-f-]{36}$ ]] || skip "Unknown partition"
if compgen -G "$vars/opencore-version-*" >/dev/null; then echo 'OpenCore variable present'; fi
listing=$(efibootmgr)
entry=$(awk -v uuid="$uuid" -F '\t' '
  /^Boot[[:xdigit:]]{4}[*] / && NF==2 {
    split(tolower($2),a,",")
    if (a[3]==tolower(uuid) && tolower($2) ~ /^hd\([0-9]+,gpt,[0-9a-f-]+,0x[0-9a-f]+,0x[0-9a-f]+\)\/\\efi\\systemd\\systemd-bootx64[.]efi$/)
      print toupper(substr($1,5,4))
  }' <<<"$listing")
[[ $entry =~ ^[0-9A-F]{4}$ ]] || skip 'No unique active systemd-boot entry on this ESP'
order=$(grep '^BootOrder: ' <<<"$listing") || skip 'Unknown boot order'
[[ $order != "BootOrder: $entry" && $order != "BootOrder: $entry,"* ]] || skip 'Already first'
echo "Verified target $entry"
[[ ${2:-inspect} == schedule ]] || exit 0
[[ $(cat /sys/class/dmi/id/product_name) == MacBookPro14,3 ]] || skip 'Unsupported model'
[[ $listing != *BootNext:* && $(efibootmgr) == "$listing" ]] || skip 'Existing selection or changed state'
if compgen -G "$vars/BootNext-*" >/dev/null; then skip 'Pending boot preserved'; fi
efibootmgr -q -n "$entry"
after=$(efibootmgr)
grep -Fx "BootNext: $entry" <<<"$after"
grep -Fx "$order" <<<"$after"
