{ pkgs }:
# Only redistribute the original BCM43602 firmware binary and its own license.
# No board calibration, personal MAC, other firmware or Nix store is included.
pkgs.runCommand "mbp143-offline-wifi" {
  nativeBuildInputs = [ pkgs.zip pkgs.bash pkgs.shellcheck ];
  firmwareSrc = pkgs.linux-firmware.src;
} ''
  mkdir -p "$out" payload/firmware
  cp ${../scripts/wifi-rescue.sh} payload/wifi-rescue.sh
  cp ${../scripts/prepare-nvram.sh} payload/prepare-nvram.sh
  cp ${../LICENSE} payload/LICENSE
  cp ${../offline/README.txt} payload/README.txt
  cp ${../docs/OFFLINE.md} payload/INSTALLATION.fr.md
  cp ${../docs/OFFLINE.en.md} payload/INSTALLATION.en.md
  cp "$firmwareSrc/brcm/brcmfmac43602-pcie.bin" payload/firmware/
  # linux-firmware migrated SPDX notices into LICENSES/; accept the exact
  # Broadcom BCM43xx notice regardless of its location, fail if ambiguous.
  mapfile -t notices < <(find "$firmwareSrc" -iname '*broadcom*bcm43xx*' -type f | LC_ALL=C sort)
  if [ "''${#notices[@]}" -ne 1 ]; then
    echo "Expected exactly one Broadcom BCM43xx firmware license"
    printf '%s\n' "''${notices[@]}"
    find "$firmwareSrc" -iname '*broadcom*' -iname '*licen*' | head -40
    exit 1
  fi
  cp "''${notices[0]}" payload/firmware/
  test -s payload/firmware/brcmfmac43602-pcie.bin
  shellcheck payload/*.sh
  (
    cd payload
    bash wifi-rescue.sh --help
    sha256sum LICENSE README.txt INSTALLATION.*.md *.sh firmware/* > SHA256SUMS
    sha256sum -c SHA256SUMS
    # Stable timestamps and file order.
    chmod -R u+w .
    find . -exec touch -t 198001010000 {} +
    find . -type f | LC_ALL=C sort | zip -X -9 "$out/mbp143-offline-wifi.zip" -@
  )
  (cd "$out"; sha256sum mbp143-offline-wifi.zip > SHA256SUMS)
''
