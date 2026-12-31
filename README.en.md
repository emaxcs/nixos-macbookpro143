# Linux and NixOS for MacBookPro14,3 · 15-inch MacBook Pro 2017

[Français](README.md) · [Installation](docs/OFFLINE.en.md) · [Build on Linux](docs/PORTABLE.md) · [Hardware evidence](docs/HARDWARE.md) · [CI](https://github.com/emaxcs/nixos-macbookpro143/actions)

A NixOS profile, offline Wi-Fi rescue kit and Kbuild patches for the **Intel A1707 MacBookPro14,3 with Apple T1**. Confirm the model with `sysctl -n hw.model` in macOS. The 13-inch model and T2 Macs are outside the supported scope.

**Full profile on main · NixOS 26.11, Linux 6.18.70.** GNOME, GDM, T1Bridge Touch Bar and experimental Touch ID for sudo, Polkit and unlocking. First login requires a password. [Enroll voluntarily using GNOME or Bash](docs/TOUCH-ID.md#gnome-touch-id). Use `nixosModules.base` for manual integration without biometrics.

## Install from main

Keep the original Apple files `combined.memboot` and `FDRData` under `/boot/EFI/APPLE/EMBEDDEDOS`. Do not share them. Create one normal account with a password. With multiple accounts replace `--full` with `--gnome-touchid USER`. The 0.2.1 downloads below are for Wi-Fi rescue only. The bootstrap copies a local source snapshot and locks dependencies. To repeat an installation, replace `refs/heads/main` with the same commit ID.

1. Back up macOS, data and the EFI partition. Preserve Apple’s `EFI/APPLE/EMBEDDEDOS/combined.memboot`. Use an external disk for the first trial if possible.
2. Follow the [USB guide](docs/OFFLINE.en.md). Download the [macOS helper](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/prepare-macos.sh) and [SHA-256 checksums](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/SHA256SUMS), or the [rescue ZIP](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/mbp143-offline-wifi.zip). Keep calibration private.
3. Boot the [official x86_64 NixOS installer](https://nixos.org/download/). If needed, run `sudo bash wifi-rescue.sh --country FR` from the extracted kit, replacing FR with the actual country. This reloads the Wi-Fi driver and interrupts networking. Installation still needs network access.
4. For a standard installed system without a flake, prepare the complete profile below. For a mounted installation target under /mnt, use the [live installation guide](docs/OFFLINE.en.md).

```bash
sudo nix --extra-experimental-features 'nix-command flakes' run \
  'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap' \
  -- --full --country FR
```

**France only, optional VHT80 trial.** Add `--nvram /private/wifi-nvram.txt --fr-regrev 258` above. The default preserves your file. Only 258 was tested across a reboot. [Other revisions, results and rollback](docs/BCM43602-VHT80.md#gen31).

Add `--nvram /private/path/wifi-nvram.txt` if needed. Review the generated files, check EFI space and keep a working generation before staging the next boot.

```bash
sudo nixos-rebuild build --flake path:/etc/nixos#macbookpro143
sudo nixos-rebuild boot --flake path:/etc/nixos#macbookpro143
```

For an existing flake import `mbp143.nixosModules.full` once with the pinned kernel. The base module remains available for manual integration. `--wifi` prepares the networking workaround with the stock driver. The full profile uses unsigned external modules. Do not disable security controls.

After signing in, open **Touch ID Manager** in GNOME or run `mbp143-touchid`. Choose a finger, follow enrollment progress, then test recognition and rejection. The manager also supports deletion and shows the PAM services.

## Problems and evidence

| Symptom | Change and evidence |
|---|---|
| BCM43602 loses 5 GHz after S3 | BSS transition responses and Apple RF front-end restoration before firmware download. [Linux FEM backport](docs/BCM43602-FEM.md) awaits hardware testing. With the previous driver, three short 5 GHz resumes and one 2.4 GHz resume passed on Linux 6.18.70. [Measurements](docs/S3-FIELD-TEST.md) |
| BCM43602 limited to 40 MHz on FR/0 | [GEN 30 live tests](docs/BCM43602-VHT80.md#live) confirmed 80 MHz on primary 100 with five experimental revisions. FR/0 restored. Power, radar response and stability still need verification before deployment. |
| Audio lost after wake | Cirrus CS8409 GPIO state checks and conditional recovery. Speakers and microphone tested. Headsets and very low volume need more work. [Analysis](docs/RESUME-AUDIT.md) |
| Missing Touch Bar | HID ownership fixes, USB resume and guarded ACPI SOCW calls. Never rebind iBridge live. [Experimental Touch ID in full](docs/TOUCH-ID.md). [Details](docs/SOCW-RESUME.md) |
| Alpine Ridge PCIe errors | Targeted SXFP sequencing. External Thunderbolt transfers still require testing. [Matrix](docs/HARDWARE.md) |

The observed sleeps lasted about 3–4 seconds. Early automatic wake, long sleep, battery life and an end-to-end fresh installation remain open. GEN numbers in field reports refer to local generations independently of project releases.

## Maintenance and recovery

- [Non-Nix Kbuild](docs/PORTABLE.md) · [Driver design](docs/DRIVER-PORTING-FR-EN.md) · [Kbuild archive 0.2.1](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/mbp143-sources.tar.gz)
- [Kernel support](docs/STATUS.md) · [Changes](CHANGELOG.md) · [Audit](docs/AUDIT.md)
- [Diagnostics and rollback](docs/VALIDATION.md). On regression select the previous generation at boot, restore its configuration and lock, and retain the recovery generation.

Original code is MIT. Driver changes use GPLv2 or ISC by file. Firmware-free ZIP. Optional local download with `--firmware`. [Licensing](LICENSES.md)

[Next boot selection (Apple EFI and OpenCore)](docs/BOOT-NEXT.md)
