# MacBookPro14,3 · Linux & NixOS 0.2.0

**FR** — Le profil `--full` réunit sur Linux 6.18.70 les correctifs Wi-Fi Broadcom BCM43602, audio CS8409, Touch Bar T1 et Alpine Ridge. Trois reprises courtes à 5 GHz et une à 2,4 GHz ont réussi. Les veilles longues et le déploiement complet sur une machine vierge restent à qualifier. Préserver macOS, son EFI et un système de secours.

**EN** — The full profile combines BCM43602 Wi-Fi recovery, CS8409 audio, T1 Touch Bar and Alpine Ridge on Linux 6.18.70. Three short 5 GHz resumes and one 2.4 GHz resume passed. Long sleeps and a complete fresh installation still need testing. Preserve macOS, its EFI files and a bootable fallback.

- [Installation FR](https://github.com/emaxcs/nixos-macbookpro143/blob/v0.2.0/docs/OFFLINE.md) · [Installation EN](https://github.com/emaxcs/nixos-macbookpro143/blob/v0.2.0/docs/OFFLINE.en.md)
- `prepare-macos.sh` — préparation USB / USB setup
- `mbp143-offline-wifi.zip` — secours Wi-Fi dans la session officielle / Wi-Fi rescue for the official installer
- `mbp143-sources.tar.gz` — sources du projet et patches, télécharger les dépendances avec `make fetch` / project sources and patches, use `make fetch` for pinned dependencies
- `SHA256SUMS` — vérifier avant utilisation / verify before use

Aucune calibration personnelle ni firmware Apple inclus. No personal calibration or Apple firmware included.

[Licences / Licensing](https://github.com/emaxcs/nixos-macbookpro143/blob/v0.2.0/LICENSES.md) · MIT, GPLv2, ISC. Firmware Broadcom propriétaire dans le ZIP / proprietary Broadcom firmware in the ZIP.
