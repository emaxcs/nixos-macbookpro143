#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Inspect a built system with fresh dconf state, never the active user DB.
set -euo pipefail
system=$(realpath -e "${1:?expected system store path}")
export GSETTINGS_SCHEMA_DIR=${2:?expected GDM schema directory}
[[ -s $GSETTINGS_SCHEMA_DIR/gschemas.compiled ]]
mode=${3:-password}
pam=$system/etc/pam.d
[[ -s $pam/gdm-password ]]
case $mode in
  password) [[ ! -e $pam/gdm-fingerprint ]] ;;
  unlock)
    file=$pam/gdm-fingerprint
    grep -Eq '^auth +\[success=ok default=die\] +[^ ]+/pam_succeed_if.so quiet user = ' "$file"
    grep -Eq '^auth +\[success=ok default=die\] +[^ ]+/pam_fprintd.so max-tries=1 timeout=' "$file"
    grep -Eq '^password +required +[^ ]+/pam_deny.so' "$file"
    grep -Eq '^account +include +login( |$)' "$file"
    grep -Eq '^auth +substack +login( |$)' "$pam/gdm-password"
    grep -Eq '^auth +sufficient +[^ ]+/pam_unix.so' "$pam/login"
    grep -Eq '^session +required +[^ ]+/pam_deny.so' "$file"
    ! grep -q pam_fprintd "$pam/gdm-password" "$pam/login" || exit 1
    ;;
  *) exit 2 ;;
esac
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export HOME=$work XDG_RUNTIME_DIR=$work XDG_CONFIG_HOME=$work
export GSETTINGS_BACKEND=dconf G_DEBUG=fatal-criticals LC_ALL=C
for profile in user gdm; do
  export DCONF_PROFILE="$system/etc/dconf/profile/$profile"
  [[ -s $DCONF_PROFILE ]]
  for method in fingerprint password; do
    key=enable-$method-authentication
    expected=false
    if [[ $method == password || ( $profile == user && $mode == unlock ) ]]; then expected=true; fi
    actual=$(gsettings get org.gnome.login-screen "$key")
    writable=$(gsettings writable org.gnome.login-screen "$key")
    echo "$profile $method=$actual writable=$writable"
    [[ $actual == "$expected" && $writable == false ]]
  done
done
