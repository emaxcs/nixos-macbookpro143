#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run as the graphical user. No driver reset, display capture or biometric calls.
set -euo pipefail
control=/proc/dynamic_debug/control
selector='module appletbdrm func appletbdrm_read_response'
summarize() {
  awk '/t1bridge-display v=1 phase=reply kind=update result=ok / {ok++}
       /t1bridge-display v=1 phase=reply kind=update result=error / {err++}
       /Failed to send message|Failed to read response|No valid response/ && /appletbdrm/ {io++}
       END {printf "update_ok=%d update_error=%d transport_messages=%d\n",ok,err,io}'
}
if [[ ${1:-} == --self-test ]]; then
  result=$(printf '%s\n' 't1bridge-display v=1 phase=reply kind=update result=ok code=0' \
    't1bridge-display v=1 phase=reply kind=information result=ok code=0' \
    't1bridge-display v=1 phase=reply kind=update result=error code=-5' | summarize)
  [[ $result == 'update_ok=1 update_error=1 transport_messages=0' ]]
  echo 'Parser OK'
  exit
fi
[[ $EUID != 0 && $(cat /sys/class/dmi/id/product_name) == MacBookPro14,3 ]]
sites=$(grep -F '[appletbdrm]appletbdrm_read_response ' "$control")
[[ $sites == *'t1bridge-display'* ]] || exit 1
if [[ ${1:-} == --check ]]; then
  printf 'Trace sites: %s\n' "$(wc -l <<<"$sites")"
  exit
fi
[[ ${1:-} == --trace ]] || { echo 'Use --check or --trace' >&2; exit 2; }
if awk '$3 ~ /p/ {found=1} END {exit !found}' <<<"$sites"; then
  echo 'Tracing already enabled. Leaving it unchanged.' >&2
  exit 1
fi
systemctl --user is-active --quiet t1-touchbar.service
sudo -v
cursor=$(journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p')
[[ -n $cursor ]]
toggle() { printf '%s %sp\n' "$selector" "$1" | sudo -n tee "$control" >/dev/null; }
trap 'toggle -' EXIT
trap 'exit 130' INT TERM HUP
toggle +
systemctl --user restart t1-touchbar.service
sleep 6
toggle -
trap - EXIT INT TERM HUP
journalctl -k -b --after-cursor="$cursor" -o cat --no-pager | summarize
systemctl --user is-active t1-touchbar.service
