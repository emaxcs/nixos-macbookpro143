#!/usr/bin/env bash
# Read only the fixed EC last-wake fields in the reference Apple DSDT.
set -euo pipefail
export PATH=/run/current-system/sw/bin LC_ALL=C
umask 077
die() { echo "$*" >&2; exit 1; }
[[ $# == 0 && $EUID == 0 ]] || die 'Usage: sudo bash qualification/read-wake.sh'
[[ $(< /sys/class/dmi/id/product_name) == MacBookPro14,3 && $(uname -r) == 6.18.70 ]] || die 'Unsupported platform'
[[ $(< /sys/bus/acpi/devices/PNP0C09:00/path) == '\_SB_.PCI0.LPCB.EC__' ]] || die 'Unexpected EC'
[[ -r /proc/acpi/call && -w /proc/acpi/call ]] || die 'acpi_call unavailable'
[[ -f /run/mbp143-socw.lock ]] || die 'Missing SOCW lock'
exec 9</run/mbp143-socw.lock
flock -n 9 || die 'SOCW busy'
[[ ! -e /run/mbp143-socw && $(systemctl show -p ActiveState --value systemd-suspend.service) == inactive ]] || die 'Sleep operation in progress'
for field in WKRS LWE0 LWE1 LWE2 LWE3; do
  printf '%s.%s\n' '\_SB_.PCI0.LPCB.EC__' "$field" > /proc/acpi/call
  value=$(tr -d '\000' < /proc/acpi/call)
  [[ $value =~ ^0x[[:xdigit:]]+$ ]] || die "Unexpected response for $field"
  (( value <= 255 )) || die "Unable to read $field"
  printf '%s=0x%02x\n' "$field" "$value"
done
