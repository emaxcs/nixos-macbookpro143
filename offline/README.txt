MacBookPro14,3 Wi-Fi rescue kit (experimental)
============================================
Complete step-by-step guides: INSTALLATION.fr.md and INSTALLATION.en.md

Use on the official NixOS graphical live ISO BEFORE installation, or after
first boot. No Internet, Nix evaluation, disk formatting or kernel compilation
required. It loads the kernel's own brcmfmac driver with FWSUP disabled.
It does not permanently change any files on the installed system.

1. Extract the ZIP on a USB stick before leaving macOS.
2. On NixOS, open a terminal in the extracted directory.
3. Verify: sha256sum -c SHA256SUMS
4. Run: sudo bash wifi-rescue.sh --country FR (replace FR with actual country)
5. Connect through the normal graphical Wi-Fi menu.

If stock firmware is missing or fails to load:
  sudo bash wifi-rescue.sh --firmware --country FR
If you have the correct board-specific NVRAM from your own Mac:
  sudo bash wifi-rescue.sh --country FR --nvram ./wifi-nvram.txt

Before leaving macOS, optionally prepare the private board file:
  bash prepare-nvram.sh --reference --output wifi-nvram.txt
This explicitly downloads a pinned, hash-checked community candidate (not
certified); or use --source FILE for the correct calibration from your own card.
The kit does NOT contain proprietary board calibration, a fabricated MAC
address, Wi-Fi passwords, or Apple T1 firmware. Never copy a different board's
RF calibration to this adapter. No firmware in the ZIP. Use `bash prepare-macos.sh --source /path/board.txt` and Linux `--nvram wifi-nvram.txt` for private calibration with system firmware. For optional proprietary firmware, pass `--firmware` first on macOS and also use `--firmware` on Linux. The script fetches the binary and agreement directly from linux-firmware (20250627), verifies SHA-256 and keeps both on your private USB. Read the license before use.

NVRAM is only loaded temporarily from /run and must be kept private.

After initial installation, rerun the USB command if necessary, connect,
then apply the full experimental online profile with --full --country FR
--nvram /path/to/private/file --boot (requires preserved Apple ESP firmware).
Use --wifi instead for Wi-Fi only.
Omit --nvram if not needed. See the repository:
https://github.com/emaxcs/nixos-macbookpro143

The kit is not a complete offline NixOS installation image or cache.
If the Wi-Fi fix fails on the actual hardware, do not erase macOS.
The driver changes are experimental; reboot restores normal state.

Scripts and guides: see LICENSE (MIT).
