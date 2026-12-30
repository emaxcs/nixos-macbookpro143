#!/usr/bin/env bash
# One supervised S3 capture. Optional temporary lid wake control only.
set -euo pipefail
export PATH=/run/current-system/sw/bin
export LC_ALL=C
umask 077
die() { echo "$*" >&2; exit 1; }
power_status() {
  local ac status
  ac=$(cat /sys/class/power_supply/ADP1/online 2>/dev/null) || ac=unknown
  status=$(cat /sys/class/power_supply/BAT0/status 2>/dev/null) || status=unknown
  printf 'ADP1=%s BAT0=%s\n' "$ac" "$status"
}
if [[ $# == 1 && ${1:-} == --power-status ]]; then
  power_status
  exit 0
fi
lid_test=false
lid_control=false
power_trace=false
if [[ $# == 1 && ${1:-} == --test-lid-off ]]; then
  lid_test=true
elif [[ $# == 1 && ${1:-} == --test-lid-on ]]; then
  lid_control=true
elif [[ $# == 1 && ${1:-} == --power-s3 ]]; then
  power_trace=true
elif (( $# == 0 )) && [[ -t 0 ]]; then
  read -r -p 'Une seule veille S3 avec traces et lecture EC.WAKE. Taper S3 pour confirmer : ' answer
  [[ $answer == S3 ]] || die 'Annule avant la veille.'
elif [[ $# != 1 || ${1:-} != --one-s3 ]]; then
  die 'Usage: --power-status (read only) or sudo bash qualification/wake-s3.sh --one-s3 | --power-s3 | --test-lid-off | --test-lid-on'
fi
[[ $EUID == 0 && ${SUDO_UID:-} =~ ^[0-9]+$ && ${SUDO_GID:-} =~ ^[0-9]+$ ]] || die 'Run with sudo locally'
[[ $(< /sys/class/dmi/id/product_name) == MacBookPro14,3 && $(uname -r) == 6.18.70 ]] || die 'Unexpected hardware or kernel'
[[ $(< /sys/bus/acpi/devices/PNP0C09:00/path) == '\_SB_.PCI0.LPCB.EC__' ]] || die 'Unexpected EC'
[[ $(< /sys/power/mem_sleep) == *'[deep]'* && $(< /sys/power/pm_test) == *'[none]'* ]] || die 'Require deep and no PM test'
[[ -r /proc/acpi/call && -w /proc/acpi/call && ! -e /run/mbp143-socw ]] || die 'ACPI unavailable or unresolved SOCW cycle'
[[ $(systemctl show -p ActiveState --value systemd-suspend.service) == inactive ]] || die 'Suspend service busy'
if $lid_control; then
  hooks=$(systemctl show -p ExecStartPre --value systemd-suspend.service) || die 'Cannot verify lid control'
  [[ $hooks != *mbp143-lid-wake* ]] || die 'Invalid control: systemd overrides LID0. Use --one-s3 to observe current policy.'
fi
# Keep a failed Wi-Fi transport from contaminating the next port trial.
check_wifi_history() {
  local failures
  failures=$(journalctl -b -k -o cat --no-pager -q |
    awk '/brcmf_msgbuf_query_dcmd: Timeout|brcmf_pcie_pm_enter_D3: Timeout/ {n++} END {print n+0}') ||
    die 'Cannot check kernel journal'
  [[ $failures == 0 ]] || die 'Broadcom timeout earlier this boot. Stop S3 trials and inspect Wi-Fi first.'
}
check_wifi_history
exec 8>/run/mbp143-wake-capture.lock
flock -n 8 || die 'Capture already running'
out=$(mktemp -d /var/tmp/mbp143-wake.XXXXXXXX)
echo "Private report: $out"
trace=/sys/kernel/tracing/instances/mbp143-wake-$$
debug=$(< /sys/power/pm_debug_messages)
times=$(< /sys/power/pm_print_times)
lid=/sys/bus/acpi/devices/PNP0C0D:00/physical_node/power/wakeup
restore_lid=false
if $lid_test || $lid_control; then
  [[ $(< "$lid") == enabled && $(< /proc/acpi/button/lid/LID0/state) == *open* ]] || die 'Require open lid and lid wake enabled'
  grep -Eq '^SPIT[[:space:]]+S[0-9][[:space:]]+\*enabled' /proc/acpi/wakeup || die 'SPI wake not enabled'
fi
mkdir "$trace" || die 'Trace instance unavailable, no suspension'
# Invoked by the EXIT trap.
# shellcheck disable=SC2329
cleanup() {
  set +e
  if $restore_lid; then
    echo enabled > "$lid"
    [[ $(< "$lid") == enabled ]] && echo 'LID0 restored' || echo 'WARNING: check LID0 wake restoration' >&2
  fi
  echo 0 > "$trace/tracing_on"
  echo "$debug" > /sys/power/pm_debug_messages
  echo "$times" > /sys/power/pm_print_times
  rmdir "$trace" || echo 'Check remaining tracing instance' >&2
  chown -R "$SUDO_UID:$SUDO_GID" "$out"
}
trap cleanup EXIT
trap 'exit 130' INT TERM HUP
echo 0 > "$trace/tracing_on"
echo 2048 > "$trace/buffer_size_kb"
if grep -qw boot "$trace/trace_clock"; then echo boot > "$trace/trace_clock"; fi
cat "$trace/trace_clock" > "$out/clock"
for event in power/suspend_resume power/wakeup_source_activate power/wakeup_source_deactivate power/device_pm_callback_start power/device_pm_callback_end acpi/acpi_gpe acpi/acpi_notify rtc/rtc_set_alarm rtc/rtc_alarm_irq_enable alarmtimer/alarmtimer_fired alarmtimer/alarmtimer_suspend; do
  if [[ -e $trace/events/$event/enable ]]; then
    echo 1 > "$trace/events/$event/enable"
    echo "$event" >> "$out/events"
  fi
done
grep -qx power/suspend_resume "$out/events" || die 'Missing suspend tracepoint'
# Only in the private instance. Never start the function tracer unfiltered.
enable_power_trace() {
  local name
  local -a names=(acpi_ac_notify acpi_button_notify acpi_ec_submit_query
    pci_pme_wakeup brcmf_pcie_pm_leave_D3 brcmf_pcie_probe brcmf_pcie_remove)
  [[ -e $trace/set_ftrace_filter ]] || die 'No instance function filter'
  printf '%s\n' "${names[@]}" > "$trace/set_ftrace_filter" || die 'Function filter rejected'
  awk '{print $1}' "$trace/set_ftrace_filter" > "$out/functions"
  for name in "${names[@]}"; do
    grep -Fxq "$name" "$out/functions" || die "Missing trace function: $name"
  done
  echo function > "$trace/current_tracer" || die 'Instance function tracer unavailable'
}
if $power_trace; then enable_power_trace; fi
echo 1 > "$trace/tracing_on"
echo mbp143-marker > "$trace/trace_marker"
grep -F mbp143-marker "$trace/trace" >/dev/null || die 'Trace marker failed, no suspension'
echo 1 > /sys/power/pm_debug_messages
echo 1 > /sys/power/pm_print_times
snapshot() {
  local f
  for f in /sys/firmware/acpi/interrupts/{gpe*,ff_*,sci} /sys/power/suspend_stats/* /sys/power/pm_wakeup_irq /sys/class/rtc/rtc0/wakealarm; do
    printf '%s ' "${f##*/}"
    cat "$f" 2>/dev/null || echo unavailable
    echo
  done | sed '/^$/d' > "$out/$1.counters"
  cat /proc/acpi/wakeup > "$out/$1.acpi"
  cat /sys/kernel/debug/wakeup_sources > "$out/$1.sources"
  cat /proc/interrupts > "$out/$1.irq"
}
# The reference DSDT returns WKRS (EC offset 6) or zero when ECOK is false.
reason() {
  local result
  [[ ! -e /run/mbp143-socw ]] || return 1
  printf '%s\n' '\_SB_.PCI0.LPCB.EC__.WAKE' > /proc/acpi/call || return 1
  result=$(tr -d '\000' < /proc/acpi/call) || return 1
  [[ $result =~ ^0x[0-9a-fA-F]+$ ]] || return 1
  echo "$1 WKRS=$result" | tee -a "$out/reason"
}
fields() {
  local field value
  local -a names=(LWE0 LWE1 LWE2 LWE3 EWLO ELSW)
  if $power_trace; then names+=(EACP EWAI EWAR); fi
  for field in "${names[@]}"; do
    printf '%s.%s\n' '\_SB_.PCI0.LPCB.EC__' "$field" > /proc/acpi/call || return 1
    value=$(tr -d '\000' < /proc/acpi/call) || return 1
    [[ $value =~ ^0x[[:xdigit:]]+$ ]] || return 1
    printf '%s %s=0x%02x\n' "$1" "$field" "$value" | tee -a "$out/reason"
  done
}
reason before || die 'EC.WAKE could not be read, no suspension'
if $lid_test || $lid_control || $power_trace; then
  fields before || die 'EC field unavailable, no suspension'
fi
if $lid_test; then
  restore_lid=true
  echo disabled > "$lid"
  [[ $(< "$lid") == disabled ]] || die 'LID0 still enabled'
  grep -Eq '^LID0[[:space:]]+S[0-9][[:space:]]+\*disabled' /proc/acpi/wakeup || die 'ACPI wake still enabled'
fi
if $lid_control; then
  grep -Eq '^LID0[[:space:]]+S[0-9][[:space:]]+\*enabled' /proc/acpi/wakeup || die 'LID0 control unavailable'
fi
snapshot before
power_status | tee "$out/before.power"
start=$(date +%s)
echo 'Trace verified. One S3 request now. Leave untouched for 120 s, then wake with the power button if needed.'
rc=0
systemctl suspend || rc=$?
for ((i=0;i<100;i++)); do
  state=$(systemctl show -p ActiveState --value systemd-suspend.service)
  [[ $state == inactive || $state == failed ]] && grep -q 'suspend_resume:' "$trace/trace" && break
  sleep 0.1
done
echo 0 > "$trace/tracing_on"
power_status | tee "$out/after.power"
if ! cmp -s "$out/before.power" "$out/after.power"; then
  echo 'Power state changed. Interpret this trial separately.' >&2
fi
if [[ $state == inactive || $state == failed ]]; then
  reason after || echo 'EC.WAKE unavailable after resume'
  if $lid_test || $lid_control || $power_trace; then
    fields after || echo 'EC fields unavailable after resume'
    echo "LID0 after suspend: $(< "$lid")"
  fi
fi
snapshot after
cat "$trace/trace" > "$out/trace"
journalctl -b -k --since "@$start" -o short-monotonic --no-pager | grep -Ei 'PM:|ACPI:|wake|suspend|resume|[Tt]imeout|D3|xhci|GPE|alarmtimer' > "$out/kernel" || :
journalctl -b -u systemd-suspend.service --since "@$start" -o cat --no-pager > "$out/service"
awk 'NR==FNR {v[$1]=$2;next} $1~/^(gpe|ff_|success|fail)/ && $2!=v[$1] {print $1, v[$1], "->", $2}' "$out/before.counters" "$out/after.counters"
grep -E 'PM: suspend (entry|exit)|Low-level resume complete|failed to suspend async' "$out/kernel" || :
if $power_trace; then
  while read -r name; do
    printf '%s calls: ' "$name"
    awk -v sym="$name" '$0 ~ (": " sym "([ <+]|$)") {n++} END {print n+0}' "$out/trace"
  done < "$out/functions"
fi
echo "Trace lines: $(wc -l < "$out/trace")"
if grep -Fq "[boot]" "$out/clock" && grep -q "Low-level resume complete" "$out/kernel"; then
  awk -f "$(dirname "$0")/wake-time.awk" "$out/trace" || rc=1
else
  echo "No verified S3 timing available"
fi
exit "$rc"
