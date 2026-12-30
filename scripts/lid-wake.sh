#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Paired systemd-suspend hooks. Never toggle the shared ACPI GPE.
set -euo pipefail
export LC_ALL=C
[[ ${2:-} == suspend ]] || exit 0
[[ $(< /sys/class/dmi/id/product_name) == MacBookPro14,3 ]] || exit 0
[[ $(uname -r) == 6.18.70 ]] || exit 0
[[ ${INVOCATION_ID:-} =~ ^[0-9a-f]{32}$ ]] || exit 1
lid=/sys/bus/acpi/devices/PNP0C0D:00/physical_node/power/wakeup
state=/run/mbp143-lid-wake
umask 077
exec 9>"$state.lock"
flock -w 2 9 || exit 1
restore() {
  [[ -f $state && $(< "$state") == "$INVOCATION_ID" ]] || return 0
  echo enabled > "$lid" || { echo "mbp143: lid wake restore failed" >&2; return 1; }
  [[ $(< "$lid") == enabled ]] || { echo "mbp143: lid wake readback failed" >&2; return 1; }
  rm -- "$state"
  echo 'mbp143: restored lid wake'
}
case ${1:-} in
  pre)
    [[ ! -e $state ]] || { echo 'mbp143: unresolved lid wake state' >&2; exit 1; }
    [[ $(< /sys/power/mem_sleep) == *'[deep]'* ]] || exit 0
    [[ -r $lid && -w $lid && $(< "$lid") == enabled ]] || exit 0
    [[ $(< /proc/acpi/button/lid/LID0/state) == *open* ]] || exit 0
    grep -Eq '^SPIT[[:space:]]+S[0-9][[:space:]]+\*enabled' /proc/acpi/wakeup || exit 0
    printf '%s\n' "$INVOCATION_ID" > "$state"
    if ! echo disabled > "$lid" || [[ $(< "$lid") != disabled ]]; then
      restore
      exit 1
    fi
    if [[ $(< /proc/acpi/button/lid/LID0/state) != *open* ]]; then
      restore
      exit 0
    fi
    echo 'mbp143: open lid, lid wake temporarily disabled for S3'
    ;;
  post) restore ;;
  *) exit 1 ;;
esac
