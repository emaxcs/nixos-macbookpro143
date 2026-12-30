#!/usr/bin/env bash
# Called only by systemd-suspend.service. Never issue an unpaired wake.
set -euo pipefail
phase=${1:-}
[[ ${2:-} == suspend && ( $phase == pre || $phase == post ) ]] || exit 0
fail() { echo "mbp143-socw: $*" >&2; exit 1; }
[[ $(< /sys/class/dmi/id/product_name) == MacBookPro14,3 ]] || exit 0
[[ $(uname -r) == 6.18.* ]] || fail "unsupported kernel"
[[ ${INVOCATION_ID:-} =~ ^[0-9a-f]{32}$ ]] || fail "missing service invocation"
method='\_SB_.PCI0.XHC1.RHUB.ASOC.SOCW'
state=/run/mbp143-socw
umask 077
exec 9>"$state.lock"
flock -n 9 || fail "another call in progress"
if [[ $phase == pre ]]; then
  [[ ! -e $state ]] || fail "unresolved previous cycle"
  [[ $(< /sys/power/mem_sleep) == *'[deep]'* ]] || fail "deep sleep required"
  if [[ ${3:-hid} == t1bridge ]]; then
    [[ $(uname -r) == 6.18.70 && ! -d /sys/module/apple_ibridge ]] || fail "unexpected T1 stack"
    [[ -d /sys/module/appletbdrm && -d /sys/module/t1_cfgsel ]] || fail "T1 display unavailable"
    guard-t1-ncm t1ncm0 || fail "T1 USB configuration 2 required"
  else
    [[ $(< /sys/module/apple_ibridge/parameters/skip_acpi_power) == 1 ]] || fail "iBridge safeguard absent"
  fi
  [[ $(< /sys/bus/acpi/devices/APP7777:00/path) == "${method%.SOCW}" ]] || fail "ASOC missing"
  argument=0x0
else
  [[ -f $state && $(< "$state") == "$INVOCATION_ID" ]] || exit 0
  argument=0x1
fi
[[ -w /proc/acpi/call && -r /proc/acpi/call ]] || fail "acpi_call unavailable"
printf '%s %s\n' "$method" "$argument" > /proc/acpi/call || fail "$phase write failed"
result=$(tr -d '\000' < /proc/acpi/call) || fail "$phase read failed"
[[ $result == 0x0 ]] || fail "$phase firmware call failed"
if [[ $phase == pre ]]; then
  printf '%s\n' "$INVOCATION_ID" > "$state"
else
  rm -- "$state"
fi
echo "mbp143-socw: $phase completed"
