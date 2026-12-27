{ pkgs }:
# Text-only rescue kit. Firmware stays upstream.
pkgs.runCommand "mbp143-offline-wifi" {
  nativeBuildInputs = [ pkgs.zip pkgs.bash pkgs.shellcheck ];
} ''
  mkdir -p "$out" payload
  cp ${../scripts/wifi-rescue.sh} payload/wifi-rescue.sh
  cp ${../scripts/prepare-nvram.sh} payload/prepare-nvram.sh
  cp ${../LICENSE} payload/LICENSE
  cp ${../offline/README.txt} payload/README.txt
  cp ${../docs/OFFLINE.md} payload/INSTALLATION.fr.md
  cp ${../docs/OFFLINE.en.md} payload/INSTALLATION.en.md
  shellcheck payload/*.sh
  (
    cd payload
    bash wifi-rescue.sh --help
    sha256sum LICENSE README.txt INSTALLATION.*.md *.sh > SHA256SUMS
    sha256sum -c SHA256SUMS
    # Stable timestamps and file order.
    chmod -R u+w .
    find . -exec touch -t 198001010000 {} +
    find . -type f | LC_ALL=C sort | zip -X -9 "$out/mbp143-offline-wifi.zip" -@
  )
  (cd "$out"; sha256sum mbp143-offline-wifi.zip > SHA256SUMS)
''
