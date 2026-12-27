#!/usr/bin/env bash
# Export the committed tree and only the four reference host inputs. Never activate.
set -euo pipefail
umask 077
host=${1:-/etc/nixos}
[[ $# -le 2 && ( -z ${2:-} || ${2:-} == --btm ) ]] || {
  echo "Usage: $0 [host-directory [--btm]]" >&2
  exit 2
}
repo=$(git rev-parse --show-toplevel)
cd "$repo"
git diff --quiet HEAD -- || { echo "Commit tracked changes first" >&2; exit 1; }
for file in configuration.nix hardware-configuration.nix mbp143.nix mbp143-wifi.nvram; do
  [[ -f $host/$file && -r $host/$file && ! -L $host/$file ]] || { echo "Missing or unsafe $file" >&2; exit 1; }
done
out=$(mktemp -d /tmp/mbp143-gen8.XXXXXXXX)
echo "$out" >&2
mkdir "$out/mbp143-source"
git archive HEAD | tar -xf - -C "$out/mbp143-source"
for file in configuration.nix hardware-configuration.nix mbp143.nix mbp143-wifi.nvram; do
  install -m600 "$host/$file" "$out/$file"
done
cp "$out"/mbp143-source/templates/official-install/{flake,gen8}.nix "$out/"
sed -i '/^        .\/mbp143.nix$/a\        ./gen8.nix' "$out/flake.nix"
grep -qx '        ./gen8.nix' "$out/flake.nix"
if [[ ${2:-} == --btm ]]; then
  sed -i '/^        .\/gen8.nix$/a\        ./mbp143-source/qualification/btm-candidate.nix' "$out/flake.nix"
  grep -Fxq '        ./mbp143-source/qualification/btm-candidate.nix' "$out/flake.nix"
fi
git rev-parse HEAD > "$out.revision"
nix flake lock "path:$out"
echo "$out"
