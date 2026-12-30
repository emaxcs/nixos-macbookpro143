#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Stage only in a fresh directory, never enable services on the running host.
set -euo pipefail
src=$1
out=$2
tools=$3
systemctl=$4
stage=$5
[[ $stage == display || $stage == biometrics ]]
mkdir "$out"
units=$out/lib/systemd/system
mkdir -p "$units" "$out/lib/systemd/user" "$out/lib/udev/rules.d" "$out/lib/systemd/network"
copy_unit() {
  sed -e '/^EnvironmentFile=/d' -e '/^\[Install\]/,$d' \
    -e "s|/usr/lib/t1bridge/|$tools/|g;s|/usr/bin/systemctl|$systemctl|g" \
    "$src/$1" > "$out/lib/systemd/${2:-system}/${1##*/}"
}
copy_unit t1-touchbar-hw.socket
copy_unit t1-touchbar-hw.service
copy_unit user/t1-touchbar.service user
cat >>"$units/t1-touchbar-hw.service" <<'UNIT'
PrivateNetwork=yes
UNIT
cp "$src/99-zz-t1bridge-touchbar.rules" "$out/lib/udev/rules.d/"
sed 's/^NamePolicy=keep$/NamePolicy=\nName=t1ncm0/' "$src/50-t1bridge-ncm.link" > "$out/lib/systemd/network/50-t1bridge-ncm.link"
[[ $stage == biometrics ]] || exit 0
for unit in t1-ncm-ready@.service t1-xart-storage@.service t1bridge-keybag.service \
  t1-touchid-auth.service t1-touchid-auth.socket t1bridge-fingerprint.socket; do
  copy_unit "$unit"
done
sed -i 's/^SocketGroup=t1bridge$/SocketGroup=root/;s/^SocketMode=0660$/SocketMode=0600/;s/^DirectoryMode=0755$/DirectoryMode=0700/' "$units/t1-touchid-auth.socket"
for unit in t1-touchid-auth.service t1bridge-keybag.service t1-xart-storage@.service; do
  printf 'IPAddressDeny=any\nIPAddressAllow=fe80::/10\n' >> "$units/$unit"
done
for unit in t1-ncm-ready@.service t1-xart-storage@.service; do
  sed -i '/^\[Unit\]/a AssertPathExists=/sys/class/net/t1ncm0\nRequires=nftables.service\nAfter=nftables.service' "$units/$unit"
  printf 'ExecCondition=%s/guard-t1-ncm %%i\n' "$tools" >> "$units/$unit"
done
sed -i '/^\[Unit\]/a ConditionPathExists=/run/t1-lab-approved' "$units"/t1-{xart-storage@,touchid-auth}.service "$units"/t1bridge-keybag.service "$units"/{t1-touchid-auth,t1bridge-fingerprint}.socket
mkdir -p "$out/lib/tmpfiles.d"
cp "$src/t1bridge.conf" "$out/lib/tmpfiles.d/"
