# Install official NixOS on the 2017 MacBook Pro 15" (MacBookPro14,3)

Use main for the full profile. The 0.2.1 rescue kit only restores connectivity. Read [Apple file and account requirements](../README.en.md) and [enrollment](TOUCH-ID.md#gnome-touch-id) first.

Use the official installer and keep the project snapshot next to the host lock. The complete profile includes SOCW, SXFP and BCM43602 BTM/FEM.

[Français](https://github.com/emaxcs/nixos-macbookpro143/blob/main/docs/OFFLINE.md)

No firmware in the ZIP. Use `bash prepare-macos.sh --source /path/board.txt` and Linux `--nvram wifi-nvram.txt` for private calibration with system firmware. For optional proprietary firmware, pass `--firmware` first on macOS and also use `--firmware` on Linux. The script fetches the binary and agreement directly from linux-firmware (20250627), verifies SHA-256 and keeps both on your private USB. Read the license before use.

**Four short Wi-Fi resumes passed on the reference machine. A fresh installation still needs physical testing.** The USB kit only restores the network temporarily. The full declarative profile is applied online during or after installation. No Ethernet dock is required if the Wi-Fi rescue works. Test on an external drive first; do not erase your only working macOS installation.

## 1. Download on macOS (before going offline)

**Automated macOS preparation.** Download [prepare-macos.sh](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/prepare-macos.sh) and SHA256SUMS to a new directory. Inspect the script, verify it, then run it without sudo. It downloads and checks the USB kit. Add `--source /path/to/board.txt` only for matching local calibration. Copy the resulting mbp143 folder to a separate data drive. Skip manual ZIP extraction if this succeeds.

```bash
grep '  prepare-macos.sh$' SHA256SUMS | shasum -a 256 -c - && bash prepare-macos.sh
```

- [Official graphical NixOS x86_64 ISO](https://nixos.org/download/).
- [Offline Wi-Fi ZIP (direct download)](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/mbp143-offline-wifi.zip).
- [ZIP SHA256SUMS](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/SHA256SUMS).
- [All releases](https://github.com/emaxcs/nixos-macbookpro143/releases).

This release targets the pinned NixOS 26.11 and Linux 6.18 LTS. The ZIP is not a full offline NixOS installation cache. Have two USB drives (installer + data), a USB-C adapter, and preferably an external keyboard. With one drive, a separate readable data partition is needed; do not flash an ISO over your data.

Download the ZIP and checksum into the same folder and run on macOS:

```bash
cd ~/Downloads
grep '  mbp143-offline-wifi.zip$' SHA256SUMS | shasum -a 256 -c -
unzip mbp143-offline-wifi.zip -d mbp143
```

Continue only if the checksum says OK. Copy the extracted folder to the data USB drive. Flash the official ISO to the installer USB using the official instructions at https://nixos.org/manual/nixos/stable/. Back up macOS, data and Apple EFI to another device. Preserve the existing Apple T1 firmware file `EFI/APPLE/EMBEDDEDOS/combined.memboot` and a working recovery path. The project never modifies it.

## 2. Optional Wi-Fi board calibration (still on macOS)

In a terminal opened in the extracted folder:

```bash
sysctl -n hw.model
bash prepare-nvram.sh --reference --output wifi-nvram.txt
```

The expected model is MacBookPro14,3. The second command explicitly downloads a pinned, hash-checked community BCM43602 board dump, not a certified calibration of your machine. Prefer your own matching board file if available: `bash prepare-nvram.sh --source /path/to/private.txt --output wifi-nvram.txt`. The script only replaces the MAC; it does not change RF settings. If model detection is affected by OCLP, verify your hardware, then use `--mac` with the actual hardware MAC. Never use a placeholder. Keep the output private on USB; it is not redistributed because its redistribution license is not established.

## 3. Boot the official live ISO and restore Wi-Fi

Hold Option/Alt while powering on, select the installer EFI Boot, enter the graphical live session. Open the data USB in the file manager and open a terminal in the extracted mbp143 folder.

```bash
cat /sys/class/dmi/id/product_name
sha256sum -c SHA256SUMS
sudo bash wifi-rescue.sh --country FR
```

Replace FR with the actual country. Use the normal graphical Wi-Fi menu and test Internet access in the browser. If the stock firmware is missing or fails:

```bash
sudo bash wifi-rescue.sh --firmware --country FR
```

If a matching private board file is needed:

```bash
sudo bash wifi-rescue.sh --country FR --nvram ./wifi-nvram.txt
```

This disables firmware-side WPA offload, not WPA encryption, and uses the existing brcmfmac driver. Check both 2.4 and 5 GHz where available. If Internet still fails, stop before erasing any disk; USB phone tethering may be an alternative. The rescue only changes runtime state and must be repeated after reboot if needed.

## 4. Choose ONE installation path

### A. Recommended: graphical official installer, then full profile after first boot

Complete the official installer normally (prefer external test disk). Keep Apple EFI and firmware intact. Reboot into installed NixOS, insert the data USB again and repeat step 3 if Wi-Fi is not working. Connect to the network. The following commands assume a terminal in the USB folder and a stock non-flake `/etc/nixos`:

```bash
NVRAM="$(realpath ./wifi-nvram.txt)"
sudo nix --extra-experimental-features 'nix-command flakes' run \
  'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap' \
  -- --full --country FR --nvram "$NVRAM" --boot
```

If no calibration file is needed, remove both the NVRAM assignment and `--nvram "$NVRAM"`. The command checks the exact model and preserved T1 firmware on the mounted ESP. It prepares the host flake, locks dependencies, builds the full candidate and stages a generation for the next boot. It preserves the official storage, user and desktop configuration and never partitions disks. If an existing flake or conflicting files are detected, it stops; integrate manually using the repository template. Reboot only after successful build.


#### Keep NVRAM on the installed system

After first boot, open the data USB in the file manager. Identify its mount and locate the file:

```bash
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS
sudo find /run/media /media /mnt -type f -name 'wifi-nvram.txt' 2>/dev/null
```

Replace the example source path with the actual result. Do not overwrite an existing different file without checking:

```bash
sudo install -m 600 '/run/media/USER/USB/wifi-nvram.txt' /etc/nixos/mbp143-wifi.nvram
sudo ls -l /etc/nixos/mbp143-wifi.nvram
```

In the bootstrap command above, replace the NVRAM assignment with `NVRAM=/etc/nixos/mbp143-wifi.nvram`. Bootstrap accepts an identical existing destination and declares `wifi.nvramFile = ./mbp143-wifi.nvram;`. Copying alone is insufficient: build the generation and reboot. During manual installation the persistent destination is `/mnt/etc/nixos/mbp143-wifi.nvram` (after generating the configuration). Never publish this personal file. Bootstrap also copies it automatically when given the USB source path.

### B. Advanced: integrate during the official manual installation

After step 3, follow the official manual installation instructions for safe partitioning and mounting the intended target at /mnt, including its preserved Apple ESP. Do not format the original EFI. Generate and review the base configuration, including bootloader, user and desktop:

```bash
sudo nixos-generate-config --root /mnt
sudo nano /mnt/etc/nixos/configuration.nix
```

From the USB folder:

```bash
NVRAM="$(realpath ./wifi-nvram.txt)"
sudo nix --extra-experimental-features 'nix-command flakes' run \
  'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap' \
  -- --root /mnt --full --country FR --nvram "$NVRAM"
sudo cat /mnt/etc/nixos/mbp143.nix
sudo nixos-install --flake path:/mnt/etc/nixos#macbookpro143
```

In France only, append `--fr-regrev 258` to the bootstrap line containing `--full --country FR --nvram "$NVRAM"` for the installed system. Choices are 2, 5, 258, 514 and 770. No default. The live installer and USB file stay unchanged. [Evidence and rollback](BCM43602-VHT80.md#gen31).

Omit the assignment and NVRAM option if unnecessary. The first command prepares, but does not install. The final official command installs onto the mounted target and configures its bootloader. After successful installation reboot into the new system. The explicit shortcut `--root /mnt --full --country FR --install` also invokes nixos-install (add the private NVRAM option if needed).

## 5. What the full profile applies

| Component | Automatic integration | Physical validation still needed |
|---|---|---|
| T1 / Touch Bar | T1Bridge, GDM, Touch ID, SOCW | Long sleep and cold boot |
| Cirrus audio | CS8409 replacement built from pinned sources for selected kernel | Speakers, headphones, microphone, volume at low level using desktop audio |
| Intel / AMD GPU | Native kernel drivers, graphics enabled; no forced GPU switch or global ACPI patch | Acceleration, switching, external screen |
| Wi-Fi / Bluetooth | brcmfmac workaround, country, optional private NVRAM; native Bluetooth enabled | 2.4/5 GHz association, DHCP/DNS, Bluetooth pairing, resume |
| Keyboard / trackpad | Native applespi initrd, libinput | Keyboard, gestures, wake |
| Power / sleep | Native SMC; targeted NVMe workaround; s2idle not forced | Temperature, battery, lid, repeated suspend; not solved globally |
| SSD / NVMe | Native NVMe + Apple-only D3cold workaround | Boot, read/write, wake, no freezes |
| Webcam / Thunderbolt | UVC and Thunderbolt with SXFP, T1 USB configuration; no broad PCI disabling | Camera, ports, external devices and wake |

Use `--wifi` for the stock Wi-Fi driver with the WPA workaround. For an existing flake, review the options and replace the default module with `mbp143.nixosModules.full`. Remove conflicting settings. The external radio module requires a kernel accepting unsigned modules. Do not disable security controls.

## 6. First boot checks, then updates and rollback

```bash
mbp143-health
uname -r
lspci -nnk
lsusb
nmcli device status
iw reg get
iw dev
cat /sys/power/mem_sleep
cat /sys/module/firmware_class/parameters/path
```

The NixOS firmware directory is a generated store path, not /lib/firmware on the mutable root. Private calibration is installed into the firmware package under both Broadcom filenames; the actual kernel path above points to the merged tree. Do not push that file, MAC addresses, serial numbers or Apple EFI to Git or a public cache. Local store paths are readable.

Test each row above and retain the previous generation. The [physical checklist](https://github.com/emaxcs/nixos-macbookpro143/blob/main/docs/VALIDATION.md) includes repeated boots and sleep. Avoid raw ALSA playback and do not reload iBridge live. For a test update:

```bash
cd /etc/nixos
# Inspect the current snapshot before preparing a separate upgrade.
nix flake metadata --no-update-lock-file path:/etc/nixos
nix build --no-link --no-update-lock-file path:/etc/nixos#nixosConfigurations.macbookpro143.config.system.build.toplevel
```

Update only after checking project CI and release qualification. Reboot then repeat checks. If build fails, do not stage the result. If it fails to boot or hardware regresses, select the previous generation in the boot menu; restore the previous project snapshot and matching lock before another rebuild. Rollback does not restore user files, erased partitions or changed firmware. No unattended upgrading is enabled; do not change system.stateVersion just to upgrade. The project uses the pinned official nixpkgs and host lock, not mutable ad-hoc driver installs.

## 7. Evidence and limits

[Technical audit and licenses](https://github.com/emaxcs/nixos-macbookpro143/blob/main/docs/AUDIT.md) · [CI](https://github.com/emaxcs/nixos-macbookpro143/actions) · [Release history](https://github.com/emaxcs/nixos-macbookpro143/releases). The ZIP contains scripts, checksums and both guides; it does not contain Apple firmware, board calibration or a complete Nix store. Linux 6.18 and 6.12 are activation candidates; 7.x driver builds are compatibility checks only.
