#!/usr/bin/env bash
# Keep the GEN 8 scripts directory identical: it is an input to CS8409.
set -euo pipefail
umask 077
trial=${2:-btm}
[[ $# -le 2 && ( $trial == btm || $trial == fem ) ]] || exit 2
host=$(bash "$(dirname "$0")/../scripts/prepare-gen8.sh" "${1:-/etc/nixos}")
test -f "$host/mbp143-source/qualification/${trial}-candidate.nix"
sed -i "/^        .\/gen8.nix\$/a\\        ./mbp143-source/qualification/${trial}-candidate.nix" "$host/flake.nix"
grep -Fxq "        ./mbp143-source/qualification/${trial}-candidate.nix" "$host/flake.nix"
echo "$host"
