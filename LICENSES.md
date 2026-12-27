# Licences et redistribution / Licensing and redistribution

Le fichier [LICENSE](LICENSE) couvre les créations originales du projet, dont les recettes Nix, les scripts et la documentation, sauf mention particulière. Il ne modifie aucun droit des auteurs amont. Les correctifs ci-dessous ont été adaptés le 27 décembre 2026 pour le MacBookPro14,3. [Modifications](CHANGELOG.md) et [provenance](docs/AUDIT.md).

[MIT](LICENSE) applies to original project work including Nix recipes, tools and documentation unless otherwise indicated. Upstream rights and file notices remain in effect. The following changes were adapted for MacBookPro14,3 on 27 December 2026. See the [change log](CHANGELOG.md) and [upstream sources](docs/AUDIT.md).

| Fichiers / Files | Conditions | Origine et modification / Origin and change |
|---|---|---|
| `packages/brcmfmac-*.patch`, `packages/mbp143-{btm,fem}.h`, `tests/{btm,fem}.c` | [ISC](LICENSES/ISC.txt) | Broadcom Corporation 2012, 2014. Linux p2p.c and pcie.c, BSS transitions and radio front-end restoration |
| `packages/t1-resume.patch` | GPL-2.0-only | Ronald Tschalär 2017–2018, Apple Touch Bar HID lifecycle |
| `packages/cs8409-resume.patch` | GPL-2.0-only for project changes | davidjo and contributors, CS8409 system resume. Retain all original notices and any broader upstream permissions |
| `packages/thunderbolt-sxfp.patch`, `packages/mbp143-sxfp.h` | GPL-2.0-only | Linux tb.c, Andreas Noever 2014, Intel Corporation 2019. SXFP adaptation credited in the header |
| `scripts/adapt-cs8409-jack.py` | GPL-2.0-or-later | Takashi Iwai 2011, HDA jack list adaptation |

[Texte GPL version 2 / GPL version 2 text](LICENSES/GPL-2.0-or-later.txt) · [Linux licensing rules](https://docs.kernel.org/process/license-rules.html)

**FR** — L’archive source contient les correctifs et recettes, sans module compilé. Pour redistribuer des modules GPL, conserver les mentions et fournir les sources correspondantes complètes, y compris les modifications et scripts de construction, selon la section 3 de la GPLv2. Un simple lien vers ce dépôt ne suffit pas. Le choix « ou ultérieure » ne vaut que pour les fichiers qui le permettent explicitement.

**EN** — The source archive includes patches and build recipes, with no prebuilt drivers. When redistributing GPL binaries, preserve notices and meet GPLv2 section 3 for complete corresponding source, including changes and build scripts. A link to this repository alone is insufficient. Only files expressly allowing later versions carry that option.

## Firmware BCM43602

**FR** — Le ZIP de secours inclut un binaire propriétaire distinct, inchangé, provenant de linux-firmware. Son entrée WHENCE renvoie à `firmware/LICENCE.broadcom_bcm43xx`, incluse dans le ZIP. Usage limité aux circuits Broadcom prévus. Respecter les restrictions de redistribution et d’exportation. Aucune licence libre du dépôt ne couvre ce binaire. Aucune calibration privée ni firmware Apple ne fait partie des téléchargements.

**EN** — The rescue ZIP includes a separate, unchanged proprietary linux-firmware binary. Its WHENCE entry points to the bundled Broadcom agreement. Use only with the intended Broadcom chips and observe redistribution and export restrictions. The project's open-source licenses do not cover the binary. Private calibration and Apple firmware are excluded.
