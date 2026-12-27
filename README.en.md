# NixOS for the 2017 MacBook Pro 15" (MacBookPro14,3)

**[Hardware status](docs/HARDWARE.md)** · [GEN 7 → GEN 8](docs/GEN8.md) · [Kbuild Linux](docs/PORTABLE.md) · [Tests](docs/STATUS.md) · [Changelog](CHANGELOG.md)

GEN 7 is the local control. GEN 8 names the proposed trial independently of the NixOS generation number or Git release. The alpha.1 ZIP predates this work. The --full option leaves SOCW and SXFP disabled. Select the known working generation on regression and retain the original configuration.

**Experimental; hardware qualification is ongoing.** This project provides a
declarative, model-specific hardware profile for the official NixOS installer.
It is not a custom distribution. Gen 7 already restores CS8409 audio after S3:
internal speakers and microphone were confirmed working on the reference Mac
(headphone output remains unqualified). Gen 8 preserves that fix and focuses on
T1 / Touch Bar resume with an automated ACPI SOCW sequence, still a candidate.
Wi-Fi, Thunderbolt, full suspend reliability and battery life are not certified.
Do not erase your only working macOS installation.

[Documentation française](README.md) · [Step-by-step EN](docs/OFFLINE.en.md) · [Guide FR](docs/OFFLINE.md)

**Downloads:** [Wi-Fi rescue ZIP](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.1.0-alpha.1/mbp143-offline-wifi.zip) · [SHA256SUMS](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.1.0-alpha.1/SHA256SUMS) · [All releases](https://github.com/emaxcs/nixos-macbookpro143/releases).

Wi-Fi is only the prerequisite. The `--full` option applies the complete experimental model profile during manual official installation or after first boot. The two guides cover all components, verification and rollback.

## Official installer

No Ethernet adapter? Use the experimental [offline USB Wi-Fi rescue kit](docs/OFFLINE.md)
from the public release before starting the official installer. Run the extracted
`sudo bash wifi-rescue.sh`, connect normally, and repeat after first boot if
necessary. Use the online bootstrap with `-- --wifi --boot` for persistence.
The kit does not contain a complete offline NixOS installation closure.


Use the official x86_64 NixOS ISO from https://nixos.org/download/.
Preserve the Apple EFI partition and its T1 firmware, including
`EFI/APPLE/EMBEDDEDOS/combined.memboot`. Make a backup on a separate device.
A USB keyboard and alternative network connection may be necessary.

After first boot, the candidate bootstrap command is:

```bash
sudo nix --extra-experimental-features 'nix-command flakes' run \
  tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap
```

It checks the model and prepares a local flake and immutable dependency lock.
It never formats disks and does not activate anything by default. The official
generated configuration, storage layout, desktop and local user settings stay
local. Once qualified, `-- --boot` builds and stages a generation for the next
boot. `-- --root /mnt` prepares a mounted official installer target.
The `--candidate` flag explicitly opts in to unvalidated drivers and requires
the Apple firmware file; do not use it as a production recommendation yet.

See the [full guide (French)](README.md), the [FR/EN source-level porting guide](docs/DRIVER-PORTING-FR-EN.md), [audio/T1 resume analysis](docs/RESUME-AUDIT.md), [S3 field tests](docs/S3-FIELD-TEST.md), [audit](docs/AUDIT.md), [validation checklist](docs/VALIDATION.md) and [CI](https://github.com/emaxcs/nixos-macbookpro143/actions).
Please never publish MAC addresses, serial numbers, local Wi-Fi NVRAM or
Apple firmware with test reports.

[Portable CS8409 audio and T1 Touch Bar source fixes (FR/EN)](docs/DRIVER-PORTING-FR-EN.md) · [Fix analysis and limitations](docs/RESUME-AUDIT.md#correctifs-candidats--candidate-fixes)

[S3 diagnostics and Alpine Ridge Thunderbolt candidate](docs/S3-FIELD-TEST.md) — suspend remains unqualified.
