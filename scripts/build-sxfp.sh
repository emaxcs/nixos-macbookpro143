#!/usr/bin/env bash
set -euo pipefail
kbuild=$1 linux=$2 patchfile=$3 header=$4
shift 4
grep -qx CONFIG_USB4=m "$kbuild/.config"
grep -qx CONFIG_ACPI=y "$kbuild/.config"
if test -d "$linux"; then
  cp -r "$linux/drivers/thunderbolt" .
  chmod -R u+w thunderbolt
else
  tar -xf "$linux" --strip-components=2 --wildcards '*/drivers/thunderbolt/*'
fi
cd thunderbolt
patch --batch --forward --fuzz=0 -p1 < "$patchfile"
cp "$header" mbp143-sxfp.h
if [[ ${MBP143_PREPARE_ONLY:-0} == 1 ]]; then exit 0; fi
make -C "$kbuild" M="$PWD" "$@" \
  CONFIG_USB4_DMA_TEST= CONFIG_USB4_STREAM= KCFLAGS=-Werror modules
grep -aq 'SXFP completed' thunderbolt.ko
