#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Non-root, offline, package staging only. Input is prepare.py's output.
set -euo pipefail
[[ $EUID != 0 && $# -ge 2 ]] || { echo "Usage (non-root): build.sh WORK NEW_DESTDIR" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
work=$(realpath "$1")
dest=$(realpath -m "$2")
shift 2
jobs=${JOBS:-2}
release=${KVER:-$(uname -r)}
kdir=${KDIR:-/lib/modules/$release/build}
[[ $release =~ ^6\.18\.70([-+.][a-zA-Z0-9._+-]+)?$ && -f $kdir/Makefile ]] ||
  { echo "Requires 6.18.70 lab headers and matching KVER" >&2; exit 2; }
mkdir -m 700 "$dest"
cd "$work/t1bridge"
patch -p1 --fuzz=0 < "$here/greeter-layout.patch"
bash "$here/apply-locale.sh" "$PWD" "$here/fr"
for component in t1-cfgsel apple-t1-ncm appletbdrm-t1 uvcvideo-t1; do
  make -j"$jobs" -C "$kdir" M="$PWD/kernel/$component" "$@" modules
  for ko in kernel/"$component"/*.ko; do
    [[ $(modinfo -F vermagic "$ko") == "$release "* ]]
    install -Dm644 "$ko" "$dest/lib/modules/$release/updates/t1bridge/${ko##*/}"
  done
done
cargo build -j "$jobs" --offline --locked --release -p t1-daemons -p t1-touchbar -p t1-touchbar-hw \
  --features t1-daemons/auth-broker-service,t1-daemons/keybag-relay-service,t1-touchbar-hw/service
cargo build -j "$jobs" --offline --locked --release -p t1-import --bin t1-import-backup
if readelf -d target/release/t1-import-backup | grep -E 'lib(curl|archive|crypto)\.'; then exit 1; fi
tools=/usr/lib/t1bridge
for bin in t1-ncm-ready t1-xart-storage t1-keybag-relay t1-touchid-auth t1-touchbar t1-touchbar-hw t1-import-backup; do
  install -Dm755 "target/release/$bin" "$dest$tools/$bin"
done
install -m755 "$here/guard-t1-ncm" "$dest$tools/"
bash "$here/stage-units.sh" "$PWD/systemd" "$work/staged-units" "$tools" /usr/bin/systemctl biometrics
cp -R "$work/staged-units/lib/." "$dest/usr/lib/"
install -Dm644 "$here/isolation.nft" "$dest/usr/share/t1bridge/isolation.nft"
install -Dm644 "$PWD/systemd/t1bridge.sysusers" "$dest/usr/lib/sysusers.d/t1bridge.conf"
install -Dm644 LICENSE "$dest/usr/share/licenses/t1bridge/LICENSE"
install -m644 THIRD_PARTY_NOTICES.md "$dest/usr/share/licenses/t1bridge/"
cd "$work"
meson setup build-lib libfprint --wrap-mode=nodownload --prefix=/usr --libdir=lib \
  -Ddrivers=t1bridge -Ddoc=false -Dintrospection=false -Dinstalled-tests=false
meson compile -C build-lib -j "$jobs"
meson test -C build-lib --no-rebuild --print-errorlogs t1bridge-protocol
meson install -C build-lib --no-rebuild --destdir "$dest"
export PKG_CONFIG_PATH="$work/build-lib/meson-uninstalled${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
[[ $(pkg-config --variable=pcfiledir libfprint-2) == "$work/build-lib/meson-uninstalled" ]]
export PKG_CONFIG_POLKIT_GOBJECT_1_POLICYDIR=/usr/share/polkit-1/actions
meson setup build-daemon fprintd --wrap-mode=nodownload --prefix=/usr --libdir=lib \
  -Dpam=false -Dman=false -Dgtk_doc=false \
  -Dsystemd_system_unit_dir=/usr/lib/systemd/system -Ddbus_service_dir=/usr/share/dbus-1/system-services
meson compile -C build-daemon -j "$jobs"
meson install -C build-daemon --no-rebuild --destdir "$dest"
[[ ! -e $dest/usr/lib/security/pam_fprintd.so ]]
service=$(find "$dest" -name net.reactivated.Fprint.service -type f -print -quit)
grep -qx SystemdService=fprintd.service "$service"
sed -i "s|^Exec=.*|Exec=/usr/bin/false|" "$service"
mkdir -p "$dest/usr/lib/systemd/system/fprintd.service.d"
cat >"$dest/usr/lib/systemd/system/fprintd.service.d/approval.conf" <<'UNIT'
[Unit]
ConditionPathExists=/run/t1-lab-approved
Requires=t1bridge-fingerprint.socket t1-touchid-auth.socket t1-xart-storage@t1ncm0.service
After=t1bridge-fingerprint.socket t1-touchid-auth.socket t1-xart-storage@t1ncm0.service
UNIT
mkdir -p "$dest/usr/share/polkit-1/rules.d"
cat >"$dest/usr/share/polkit-1/rules.d/10-t1bridge-lab.rules" <<'RULE'
polkit.addRule(function(action, subject) {
  if (action.id.indexOf("net.reactivated.fprint.") === 0 &&
      (!subject.local || !subject.active || action.id.endsWith(".setusername")))
    return polkit.Result.NO;
});
RULE
echo "Staged only. No installation, signing, activation, or changes to PAM."
