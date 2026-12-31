# Licences et redistribution / Licensing and redistribution

Le fichier [LICENSE](LICENSE) couvre les créations originales du projet, dont les recettes Nix, les scripts et la documentation, sauf mention particulière. Il ne modifie aucun droit des auteurs amont. Les correctifs ci-dessous ont été adaptés le 27 décembre 2026 pour le MacBookPro14,3. [Modifications](CHANGELOG.md) et [provenance](docs/AUDIT.md).

[MIT](LICENSE) applies to original project work including Nix recipes, tools and documentation unless otherwise indicated. Upstream rights and file notices remain in effect. The following changes were adapted for MacBookPro14,3 on 27 December 2026. See the [change log](CHANGELOG.md) and [upstream sources](docs/AUDIT.md).

| Fichiers / Files | Conditions | Origine et modification / Origin and change |
|---|---|---|
| `touchid/usb-lab.patch`, `touchid/display-wake.patch` | GPL-2.0-only | T1Bridge, configuration USB, NCM et reprise de l’affichage / USB selection, NCM and display resume. [Révisions / revisions](touchid/sources.json) |
| `touchid/greeter-layout.patch` | MIT | T1Bridge contributors, 81cbdf81026a16e02f0bea74735c6b029a8ffae2. Disposition et tests Fn / Layout and Fn tests. |
| `touchid/manager/`, `tests/test_touchid_policy.py` | GPL-2.0-or-later | Gestionnaire GTK, même choix que fprintd. / GTK manager, same license choice as fprintd. |
| `touchid/pam-generic-prompt.patch`, `touchid/pam-polkit-locale.patch` | GPL-2.0-or-later | fprintd, Daniel Drake et Bastien Nocera. Invite générique / Generic authentication prompt |
| `packages/brcmfmac-vht80-diag.patch` | [ISC](LICENSES/ISC.txt) | Broadcom Corporation 2010, 2014. Linux cfg80211.c and pcie.c, opt-in observation only, 31 December 2026 |
| `qualification/vht80-macos.pl` | MIT | Apple80211 request layout adapted from [Julien Roncaglia, 2026](https://github.com/vbfox/brcmfmac-country-tables/tree/9a4597995b03f5d71829be6212a407e5442c405d). Notice included in the script. |
| `packages/brcmfmac-btm.patch`, `packages/mbp143-btm.h`, `packages/linux-dab5da625c6c.patch`, `tests/{btm,fem}.c` | [ISC](LICENSES/ISC.txt) | Broadcom Corporation 2012, 2014. Linux p2p.c and pcie.c, BSS transitions and [Sergey Armodin’s FEM change](docs/BCM43602-FEM.md) |
| `packages/t1-resume.patch` | GPL-2.0-only | Ronald Tschalär 2017–2018, Apple Touch Bar HID lifecycle |
| `packages/cs8409-resume.patch` | GPL-2.0-only for project changes | davidjo and contributors, CS8409 system resume. Retain all original notices and any broader upstream permissions |
| `packages/thunderbolt-sxfp.patch`, `packages/mbp143-sxfp.h` | GPL-2.0-only | Linux tb.c, Andreas Noever 2014, Intel Corporation 2019. SXFP adaptation credited in the header |
| `scripts/adapt-cs8409-jack.py` | GPL-2.0-or-later | Takashi Iwai 2011, HDA jack list adaptation |

[Texte GPL version 2 / GPL version 2 text](LICENSES/GPL-2.0-or-later.txt) · [Linux licensing rules](https://docs.kernel.org/process/license-rules.html)

**FR** — L’archive source contient les correctifs et recettes, sans module compilé. Pour redistribuer des modules GPL, conserver les mentions et fournir les sources correspondantes complètes, y compris les modifications et scripts de construction, selon la section 3 de la GPLv2. Un simple lien vers ce dépôt ne suffit pas. Le choix « ou ultérieure » ne vaut que pour les fichiers qui le permettent explicitement.

**EN** — The source archive includes patches and build recipes, with no prebuilt drivers. When redistributing GPL binaries, preserve notices and meet GPLv2 section 3 for complete corresponding source, including changes and build scripts. A link to this repository alone is insufficient. Only files expressly allowing later versions carry that option.

## Firmware BCM43602

Aucun firmware dans le ZIP. Pour la calibration privée avec le firmware système, utiliser `bash prepare-macos.sh --source /chemin/carte.txt`, puis `--nvram wifi-nvram.txt` sous Linux. Pour ajouter le firmware propriétaire de secours, placer `--firmware` en premier sur macOS puis utiliser `--firmware` sous Linux. Le script télécharge le binaire et son contrat depuis linux-firmware (20250627), contrôle leurs SHA-256 et les garde sur la clé privée. Lire la licence avant utilisation.

No firmware in the ZIP. Use `bash prepare-macos.sh --source /path/board.txt` and Linux `--nvram wifi-nvram.txt` for private calibration with system firmware. For optional proprietary firmware, pass `--firmware` first on macOS and also use `--firmware` on Linux. The script fetches the binary and agreement directly from linux-firmware (20250627), verifies SHA-256 and keeps both on your private USB. Read the license before use.
