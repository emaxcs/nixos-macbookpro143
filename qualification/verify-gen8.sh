#!/usr/bin/env bash
# Read-only checks on the reference system, before any installation.
set -euo pipefail
candidate=$(realpath -e "${1:?supply the built NixOS system}")
base=$(realpath -e /run/booted-system)
[[ $candidate != "$base" && $(< /sys/class/dmi/id/product_name) == MacBookPro14,3 ]]
[[ $(realpath "$base/kernel") == "$(realpath "$candidate/kernel")" ]]
cmp "$base/kernel-params" "$candidate/kernel-params"
grep -qw 'apple_ibridge.skip_acpi_power=1' "$candidate/kernel-params"
grep -qx acpi_call "$candidate/etc/modules-load.d/nixos.conf"
unit=$candidate/etc/systemd/system/systemd-suspend.service.d/overrides.conf
grep -E '^Exec(StartPre|StopPost)=' "$unit"
for phase in 'ExecStartPre pre' 'ExecStopPost post'; do
  hook=$(sed -n "s|^${phase% *}=\\([^ ]*\\) ${phase#* } suspend$|\\1|p" "$unit")
  [[ -x $hook && $hook == */bin/mbp143-t1-socw ]]
done
version=$(uname -r)
[[ $version == 6.18.* ]]
for name in apple_ibridge apple_touchbar snd_hda_codec_cs8409 thunderbolt acpi_call; do
  file=$(modinfo -b "$candidate/kernel-modules" -k "$version" -n "$name")
  [[ $file == */updates/* || $name == acpi_call ]]
  [[ $(modinfo -F vermagic "$file") == "$version "* ]]
  printf '%s %s\n' "$name" "$(realpath "$file")"
  deps=$(modprobe -C "$candidate/etc/modprobe.d" -d "$candidate/kernel-modules" -S "$version" --show-depends "$name")
  grep -Fq "$file" <<< "$deps"
  if [[ $name == apple_ibridge ]]; then
    [[ $(grep -o 'skip_acpi_power=1' <<< "$deps" | wc -l) == 1 ]]
  fi
done
# Conservative provision for both files even if the kernel is already on the ESP.
mountpoint -q /boot
free=$(df -B1 --output=avail /boot | tail -1)
bytes=$(( $(stat -Lc %s "$candidate/kernel") + $(stat -Lc %s "$candidate/initrd") ))
echo "kernel + initrd = $bytes bytes, ESP available = $free bytes"
(( free > bytes + 8 * 1024 * 1024 )) || { echo "Insufficient safety margin" >&2; exit 1; }
