# Kbuild sans Nix / Kbuild without Nix

Pilotes x86_64 pour MacBookPro14,3 uniquement. Construire sans privilèges sur une machine de développement est possible. Vérifier le DMI avant tout déploiement. Seul le banc de compilation Linux avec outils fournis par Nixpkgs a été testé. Aucune autre distribution n'a été démarrée dans cette campagne.

Target only the x86_64 MacBookPro14,3. Cross-host unprivileged builds are possible. Check DMI before deployment. The tested Linux toolchain came from Nixpkgs. No other distribution was booted in this campaign.

| Environnement ciblé / target | En-têtes et outils à prévoir / prerequisites |
|---|---|
| Debian, Ubuntu | build-essential, linux-headers correspondant au noyau / matching release |
| Fedora | gcc, make, kernel-devel correspondant / matching release |
| Arch Linux | base-devel, linux-headers ou / or linux-lts-headers |
| openSUSE | devel_basis, kernel-devel et / and kernel-default-devel |
| Autres / others | Kbuild préparé / prepared Kbuild, .config, Module.symvers, include/config/kernel.release |

Bash, GNU Make, tar, xz, patch, Git, Python 3.12+, kmod, GCC/binutils, libelf, OpenSSL, pahole selon le noyau / as required by the kernel. Vérifier que le compilateur correspond au noyau / Match the kernel toolchain.

```bash
export KVERSION=6.18.70
export KDIR="/lib/modules/$KVERSION/build"
export DRIVERS="audio t1"   # sxfp séparément / separately
make fetch
make -j2 modules
export DESTDIR="$(mktemp -d)"
make install
find "$DESTDIR" -name '*.ko' -exec modinfo -F vermagic {} \;
make uninstall
```

**FR** Seul fetch utilise Internet. Pour travailler hors ligne, transporter le cache `~/.cache/mbp143` ou définir CACHE, AUDIO_SRC et T1_SRC (arbres extraits sans .git), LINUX_SRC (archive xz). Les arbres sont contrôlés avec les révisions et empreintes NAR SHA-256 de flake.lock. Les archives Linux sont épinglées dans [linux.sha256](../portable/linux.sha256). Cibles exactes 6.12.123, 6.18.70, 7.3.10, 7.4.0. Les suffixes de distribution ne garantissent pas la compatibilité des sources. Refuser les noyaux aux correctifs divergents jusqu'à audit de leurs sources et symboles. Tester `DRIVERS=sxfp` séparément, uniquement en laboratoire.

**EN** Only fetch uses the network. Copy the cache or provide the extracted driver trees and xz kernel archive using the variables above. The portable verifier consumes flake.lock revisions and NAR SHA-256 digests and the pinned Linux SHA-256 list. A matching version suffix cannot verify downstream ABI patches. Audit distribution changes before packaging. Use `DRIVERS=sxfp` only for an isolated experiment.

**FR** T1 produit apple-ibridge et apple-touchbar. L'audio remplace le codec CS8409 modulaire avec récupération GEN 7. SXFP recompile le sous-système Thunderbolt complet avec CONFIG_USB4=m et ACPI. Une correction PCI intégrée ou un pilote compilé en dur exige une reconstruction noyau. Voir [architecture](DRIVER-PORTING-FR-EN.md). Le projet ne fournit pas de DKMS automatique. Un paquet DKMS local devrait refaire la vérification à chaque ABI. SOCW reste une intégration systemd séparée nécessitant acpi_call et toutes les [gardes](SOCW-RESUME.md).

**EN** T1 produces two modules. Audio replaces the modular codec with GEN 7 recovery. SXFP rebuilds the Thunderbolt subsystem with modular USB4 and ACPI. Built-in drivers and PCI core changes require rebuilding the kernel. No automatic DKMS hooks are installed. A downstream DKMS package would need to revalidate every target ABI. SOCW requires the separate systemd integration, acpi_call and all documented guards.

**FR** install et uninstall ne visent qu'un DESTDIR de préparation, sous lib/modules/$KVERSION/updates/mbp143. Conserver les sorties pour la comparaison avant retrait. Vérifier modules.builtin, les alias HID Apple et les paquets concurrents. Ne jamais écraser kernel/. Pour un paquet local, signer les .ko avec scripts/sign-file et une clé de confiance avant compression si Secure Boot l'exige. Conserver la clé hors dépôt. Après installation ou retrait autorisé via le gestionnaire de paquets, régénérer les index avec depmod -a pour la version visée, puis l'initramfs avec update-initramfs, dracut ou mkinitcpio selon la distribution. Vérifier modinfo -n, modprobe --show-depends et les modules embarqués avant redémarrage. Conserver un noyau de secours. Aucun firmware ou fichier NVRAM n'est requis pour construire.

**EN** install and uninstall only stage files under the dedicated updates directory. Keep outputs for byte comparison. Check built-ins, Apple HID aliases and competing packages. Never overwrite distribution files. Sign modules with the kernel sign-file utility and a trusted private key before compression where required. Keep keys private. Following approved package installation or removal, run depmod for that release and regenerate its initramfs using the distribution tool above. Check resolution and initramfs contents, retain a fallback kernel and reboot only with approval. Remove the package and repeat those steps to restore stock drivers. Builds require no Apple firmware or calibration files.

## Sources modifiables / Editable sources

FR — Depuis la racine de l’archive source, définir KDIR et KVERSION comme ci-dessus. Pour obtenir le code corrigé avant compilation, choisir un dossier inexistant. Le paquet source contient les recettes, les références verrouillées et les [patches communs](../packages). Conserver le cache après le premier téléchargement pour reconstruire hors ligne.

EN — From the unpacked project root, set KDIR and KVERSION as above. Choose a new directory for the patched sources. The archive contains recipes, pinned references and the shared patches. Keep the download cache for offline builds.

```bash
export DRIVERS="audio t1 wifi sxfp"
make fetch
export WORKTREE="$PWD/patched-$KVERSION"
make prepare
# After reviewing or editing the Wi-Fi driver
make -C "$KDIR" M="$WORKTREE/brcmfmac" modules
# Clean build of all five modules from the original pins
make modules WORKTREE="$PWD/rebuild-$KVERSION"
```

FR — Pour isoler le Wi-Fi, sélectionner seulement `DRIVERS=wifi`. [wifi.sh](../portable/wifi.sh) exige brcmfmac modulaire et PCIe, applique BTM puis le [rétroportage FEM](BCM43602-FEM.md) sans fuzz si absent. Le module produit porte le nom du pilote standard. Ne pas installer les autres modules émis par Kbuild. Comparer les sources préparées à une copie propre et reporter les modifications dans les patches avant de relancer la matrice.

EN — Use `DRIVERS=wifi` for Wi-Fi alone. The shared helper requires modular brcmfmac with PCIe and applies BTM then the [FEM backport](BCM43602-FEM.md) without fuzz if absent. Only package brcmfmac.ko from this subtree. Diff the edited sources against a clean preparation and update the shared patches before rerunning the matrix. A new `make modules` starts from the pins and will not pick up local edits.
