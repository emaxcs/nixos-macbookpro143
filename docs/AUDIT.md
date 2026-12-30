# Audit technique — 2026-12-26

## Consolidation

Les profils, correctifs et tests ont été comparés par contenu. Les résultats matériels sont regroupés dans [le dossier matériel](HARDWARE.md). Les configurations privées et les journaux bruts restent hors dépôt.

Profiles, patches and tests were compared by content. See the [deployment audit](GEN8.md) and [portable build](PORTABLE.md). Private configurations and raw logs stay outside the repository.

## Références primaires et licences

| Source | Usage | Licence constatée / statut |
|---|---|---|
| [NixOS/nixpkgs, commit stable](https://github.com/NixOS/nixpkgs/tree/a70507a5bf7d2cf17e49402ec3da4471a4d2867d) | NixOS 26.11, packaging, kernel matrix | Nixpkgs MIT (paquets sous licences distinctes) |
| [nixos-hardware, MacBook Pro](https://github.com/NixOS/nixos-hardware/tree/master/apple/macbook-pro) | Référence initrd Apple SPI et microcode ; pas de profil 14,3 constaté | CC0-1.0 |
| [AJ-dev-i60/t1-touchbar, commit](https://github.com/AJ-dev-i60/t1-touchbar/tree/20d65c7b0fe6d05ea9734f869b27384a62de5109) | iBridge et Touch Bar ; sources déjà patchées ; skip_acpi_power | GPL-2.0 pour pilote ; MIT pour documentation/installateur |
| [davidjo/snd_hda_macbookpro, commit](https://github.com/davidjo/snd_hda_macbookpro/tree/1931615d723899f64b352e9e7ed2368c21c49728) | CS8409 Apple ; scripts pré-6.17 et post-6.17 | GPL-2.0, conserver en-têtes originaux |
| [nohzafk/omarchy-macbookpro-t1](https://github.com/nohzafk/omarchy-macbookpro-t1) | Guide T1, NVRAM, ACPI; PR ouvertes | Pas de licence générale déclarée ; ne pas recopier le dépôt |
| [gavinmclelland/omarchy-macbookpro14-3](https://github.com/gavinmclelland/omarchy-macbookpro14-3) | Cas exact 14,3, audio et webcam | Pas de licence générale déclarée ; référence uniquement |
| [projectmushroom/macbookpro143-linux-fixes](https://github.com/projectmushroom/macbookpro143-linux-fixes) | ESP/T1 ; automatisation Arch | Pas de licence générale déclarée ; référence uniquement |
| [gurkein/mbp143-ubuntu-compat](https://github.com/gurkein/mbp143-ubuntu-compat) | Noyau Ubuntu expérimental, AMDGPU/Thunderbolt/SBS/ACPI | MIT outils originaux, CC BY 4.0 docs, licences par fichier pour code importé ; ne pas reprendre les .deb Ubuntu |
| [parport0/mbp-t1-touchbar-driver](https://github.com/parport0/mbp-t1-touchbar-driver) | Option historique noyaux 6.x | Pas de licence générale déclarée dans métadonnées ; non intégrée |

Les fontes de code du pilote sont récupérées par Nix à des commits immuables, non copiées dans cette archive. Les recettes locales sont fournies sous MIT ; les modifications des patches et les binaires GPL restent soumis à leur licence, avec conservation des sources correspondantes et notices en cas de redistribution.

## Matériel : nécessaire vs hypothétique

| Fonction | Matériel / pilote | Action v0.1 |
|---|---|---|
| Clavier / trackpad | SPI Apple, applespi mainline depuis 5.3 | Modules initrd, libinput ; aucun ancien DKMS SPI |
| SSD | NVMe Apple | Standard ; workaround D3cold optionnel uniquement sur PCI vendor Apple + classe NVMe |
| GPU | Intel i915 + Radeon amdgpu + gmux | Mainline ; aucune option ACPI/GPU forcée ; transitions GPU et écran externe à tester |
| Touch Bar | Apple iBridge 05ac:8600 | T1Bridge dans full. Pilote HID AJ réservé au profil alternatif |
| Webcam | UVC exposé par T1 | T1 normal et config 1 nécessaires, pas de pilote webcam arbitraire |
| Son | Cirrus CS8409 + amplis MAX98706 selon variante | Driver davidjo construit pour ABI exacte, module de remplacement ; pas de DSP custom, pas de raw ALSA |
| Wi-Fi | BCM43602/brcmfmac | Firmware redistribuable standard ; option NVRAM locale seulement si besoin |
| Bluetooth | Broadcom | Pilote standard à tester ; pas de fichier firmware présumé |
| Veille | NVMe, AMDGPU, Thunderbolt, ACPI et iBridge | Non résolue globalement ; s2idle et NVMe opt-in séparés |
| Ventilateurs | Apple SMC | applesmc, firmware ; pas de service de ventilation tiers imposé |
| Touch ID | T1 SEP | [T1Bridge expérimental](TOUCH-ID.md#gnome-touch-id), sudo, Polkit et déverrouillage dans full |
| Firmware T1 | Données Apple sur ESP | Sauvegarde hors Git ; jamais généré, effacé ou écrit par module |

## Risques et provenance de la veille

[PR #5](https://github.com/nohzafk/omarchy-macbookpro-t1/pull/5) documente la différence entre 13 et 15 pouces, avec test sur 13,3 : écran noir en deep, USB-C perdu en s2idle, Touch Bar non restaurée. Un contournement plus large y désactive la gestion PCI et décharge Thunderbolt. Non porté tel quel : risque d'autonomie, disques externes, changements GPU, différences 2016/2017. Ne pas appliquer ces options globalement sans test.

[PR #2](https://github.com/nohzafk/omarchy-macbookpro-t1/pull/2) rapporte réussite 14,3 / Omarchy / 7.1.9, mais non fusionnée. [PR #7](https://github.com/nohzafk/omarchy-macbookpro-t1/pull/7) et [#8](https://github.com/nohzafk/omarchy-macbookpro-t1/pull/8) documentent rupture de l'ancienne API ACPI sur 7.3. Le fork AJ choisi utilise déjà platform_driver ; cela ne prouve pas sa compilation sur toutes les versions actuelles. L'auteur a testé 7.0.0-27 Ubuntu sur 14,3, pas les noyaux NixOS.

## Nixpkgs : versions vérifiées

- [aliases kernel du commit](https://github.com/NixOS/nixpkgs/blob/a70507a5bf7d2cf17e49402ec3da4471a4d2867d/pkgs/top-level/linux-kernels.nix) : linux_default = 6.18, linux_latest = 7.4.
- [manifest exact](https://github.com/NixOS/nixpkgs/blob/a70507a5bf7d2cf17e49402ec3da4471a4d2867d/pkgs/os-specific/linux/kernel/kernels-org.json) : 6.12.123, 6.18.70, 7.3.10, 7.4.
- [kernel.org support](https://www.kernel.org/releases.html) : lignes longterm à distinguer de stable.
- Audio 6.12 : ancien layout sound/pci/hda. Audio 6.18 et 7.x : sound/hda/codecs/cirrus.
- Adaptateur Python 7.x : deux hunks de contexte échouaient pour cs8409.h ; ajout du nouvel include et des champs speaker_muted / delay_jack_detect au contexte, sans retirer le code upstream. Les deux patches modernes passent ensuite git apply --check sur 7.3.10 et 7.4. Recompiler reste obligatoire : API, symboles et comportement peuvent différer.

Aucun échantillon de firmware Apple ni MAC personnelle n'est inclus. Pas de garantie de compatibilité physique des quatre kernels.

Adaptateur jack-table : GPL-2.0-or-later, insertion inspirée de Linux hda_jack.c (Takashi Iwai, 2011), avec notice dans scripts/adapt-cs8409-jack.py. Le reste des recettes originales conserve sa licence MIT.
