#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run as a normal user on NixOS with the pinned flake package paths.
set -euo pipefail
[[ $EUID != 0 && $# == 4 ]] || exit 2
umask 077
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/etc/pam.d"
touch "$work/etc/t1-disposable"
echo 'root:x:0:0::/:/bin/false' >"$work/etc/passwd"
echo 't1fixture:x:1000:1000::/:/bin/false' >>"$work/etc/passwd"
hash=$(printf '%s\n' fixture-only | "$4/bin/openssl" passwd -6 -stdin)
printf 't1fixture:%s:19000:0:99999:7:::\n' "$hash" >"$work/etc/shadow"
# Exercise the generated sudo service under a private PAM service name.
trial() {
  install -m 0600 "$5" "$work/etc/pam.d/t1-test" || return 1
  timeout 15 bwrap --unshare-all --die-with-parent --new-session --clearenv \
  --uid 0 --gid 0 --ro-bind /nix/store /nix/store --dev /dev --proc /proc \
  --ro-bind "$work/etc" /etc \
  --ro-bind "$3/bin/unix_chkpwd" /run/wrappers/bin/unix_chkpwd --setenv DBUS_SYSTEM_BUS_ADDRESS unix:path=/no-bus \
  -- "$1"
}
trial "$@" "$2"
result=$(trial "$@" "${1%/*}/rejected")
printf '%s\n' "$result"
[[ $(grep -cx 'PAM_MAXTRIES fixture' <<<"$result") == 3 ]]
