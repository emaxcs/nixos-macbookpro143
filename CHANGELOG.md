# Changelog

## main

- [BCM43602 VHT80](docs/BCM43602-VHT80.md#gen31) - Option française facultative `--fr-regrev` pour le profil complet. 100/80 observé après redémarrage avec 258. / Optional French revision for full installs. Channel 100 at 80 MHz observed after one reboot with 258.

- [BCM43602](docs/BCM43602-FEM.md) - remplacement du code FEM local par le correctif Linux dab5da625c6c. BTM reste indépendant. / Replace local FEM code with Linux dab5da625c6c. Keep BTM separate.

- GNOME et Touch Bar dès GDM, inscription Touch ID volontaire, préchargement après autorisation et trousseau existant. Mot de passe à la première connexion et en secours. Détection EFI en lecture seule par défaut.
- GNOME and Touch Bar at GDM, optional Touch ID enrollment and warmup after approval with an existing keybag. Password at initial login and for fallback. EFI inspection is read-only by default.

## v0.2.1

- Aucun firmware dans le ZIP. Pour la calibration privée avec le firmware système, utiliser `bash prepare-macos.sh --source /chemin/carte.txt`, puis `--nvram wifi-nvram.txt` sous Linux. Pour ajouter le firmware propriétaire de secours, placer `--firmware` en premier sur macOS puis utiliser `--firmware` sous Linux. Le script télécharge le binaire et son contrat depuis linux-firmware (20250627), contrôle leurs SHA-256 et les garde sur la clé privée. Lire la licence avant utilisation.
- No firmware in the ZIP. Use `bash prepare-macos.sh --source /path/board.txt` and Linux `--nvram wifi-nvram.txt` for private calibration with system firmware. For optional proprietary firmware, pass `--firmware` first on macOS and also use `--firmware` on Linux. The script fetches the binary and agreement directly from linux-firmware (20250627), verifies SHA-256 and keeps both on your private USB. Read the license before use.

## v0.2.0

- Profil complet unique, Wi-Fi BTM et FEM, kit USB vérifié et sources préparées par Kbuild / Unified full profile, BTM and FEM fixes, verified USB kit and editable Kbuild sources.

- Encadrement du service de veille, verrou SOCW et paramètre iBridge unique / paired suspend drop-in, SOCW locking and one iBridge option.
- Instantané local du projet et préparation GEN 8 sans activation / local project snapshot and isolated GEN 8 preparation.
- Kbuild hors Nix, intégrité, staging et matrice / portable Kbuild, integrity checks, staging and matrix.
- Mesures avant/après, contrôle du système construit / before and after reports and system preflight.
- [Qualification et limites / Qualification and limits](docs/STATUS.md). Quatre reprises Wi-Fi courtes réussies, veille longue ouverte / Four short Wi-Fi resumes passed, long sleep pending.

## v0.1.0-alpha.1

Kit de secours Wi-Fi historique / historical Wi-Fi rescue kit. Les changements ci-dessus lui sont postérieurs / the changes above postdate this release.
