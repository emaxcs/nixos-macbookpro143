#!/usr/bin/env bash
# Read only. MBP_SYSFS is a fixture root for tests.
set -euo pipefail
sys=${MBP_SYSFS:-/sys}
fail=0
model=$(cat "$sys/class/dmi/id/product_name" 2>/dev/null || true)
if [[ "$model" != MacBookPro14,3 ]]; then
  printf 'FAIL model: %s (expected MacBookPro14,3)\n' "${model:-unknown}"
  exit 2
fi
printf 'PASS model: %s\n' "$model"
t1=missing
for d in "$sys"/bus/usb/devices/*; do
  [[ -r "$d/idVendor" && -r "$d/idProduct" ]] || continue
  [[ $(cat "$d/idVendor") == 05ac ]] || continue
  case $(cat "$d/idProduct") in
    8600) t1=normal; break ;;
    1281) t1=recovery ;;
  esac
done
if [[ $t1 == normal ]]; then
  echo 'PASS T1 iBridge 05ac:8600'
else
  printf 'FAIL T1 state: %s; inspect preserved Apple ESP before proceeding\n' "$t1"
  fail=1
fi
if [[ -r "$sys/module/apple_ibridge/parameters/skip_acpi_power" ]]; then
  guard=$(cat "$sys/module/apple_ibridge/parameters/skip_acpi_power")
  if [[ $guard == 1 ]]; then echo 'PASS T1 ACPI freeze guard pinned'; else
    printf 'FAIL T1 ACPI guard=%s (expected 1)\n' "$guard"; fail=1
  fi
else
  echo 'INFO T1 candidate not loaded or parameter absent'
fi
for interface in "$sys"/class/net/*; do
  [[ -d "$interface/wireless" && -r "$interface/address" ]] || continue
  mac=$(cat "$interface/address")
  if [[ $mac == 00:90:4c:* ]]; then
    echo 'WARN Broadcom placeholder MAC detected; inspect local firmware'
  fi
done
for nvme in "$sys"/class/nvme/nvme*; do
  [[ -r "$nvme/device/d3cold_allowed" ]] || continue
  printf 'INFO %s d3cold_allowed=%s\n' "${nvme##*/}" "$(cat "$nvme/device/d3cold_allowed")"
done
if [[ -z ${MBP_SYSFS:-} ]]; then
  printf 'INFO kernel %s\n' "$(uname -r)"
  modinfo -n snd_hda_codec_cs8409 2>/dev/null || echo 'INFO CS8409 module unavailable'
fi
echo 'INFO This does not certify playback, webcam, suspend or battery life.'
exit "$fail"
