#!/usr/bin/env bash
# Package only a clean tracked tree and the verified Nix Wi-Fi output.
set -euo pipefail
export LC_ALL=C
kit=$(realpath -e "${1:?offline-wifi output required}")
out=${2:?new output directory required}
git diff --quiet HEAD -- || { echo "Commit changes first" >&2; exit 1; }
python3 .github/check-public-tree.py
(cd "$kit"; sha256sum -c SHA256SUMS)
mkdir "$out"
git archive --format=tar --prefix=mbp143/ HEAD | gzip -n >"$out/mbp143-sources.tar.gz"
cp "$kit/mbp143-offline-wifi.zip" offline/prepare-macos.sh "$out/"
(
  cd "$out"
  sha256sum mbp143-offline-wifi.zip mbp143-sources.tar.gz prepare-macos.sh > SHA256SUMS
  sha256sum -c SHA256SUMS
)
python3 .github/check-assets.py "$out"
