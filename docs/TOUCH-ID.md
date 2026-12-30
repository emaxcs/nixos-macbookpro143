# Apple T1 Touch ID · MacBookPro14,3 · laboratoire Linux

[Installation actuelle, inscription et suppression / Current setup, enrollment and deletion](#gnome-touch-id)

Le profil complet active la biométrie expérimentale. Le profil de base la laisse désactivée. Les notes par génération décrivent les essais successifs. Les commandes de laboratoire ne sont pas nécessaires pour une installation standard.

Full enables experimental biometrics. Base leaves them disabled. The generation notes below describe historical tests. Standard installations do not require lab commands.

## Référence avant intégration / Baseline

Le 28 décembre 2026, branche dédiée issue de main af4cdf8. Aucun changement
du chantier S3. GEN 11, Linux 6.18.70, deep. Le contrôleur Intel xHCI héberge
iBridge 05ac:8600 en configuration 1 sur trois configurations annoncées.
Les interfaces 0 et 1 utilisent uvcvideo, 2 et 3 usbhid. apple_ibridge et
apple_touchbar utilisent HID. Le réveil USB est autorisé. Aucun module PAM
d’empreinte trouvé dans les fichiers de configuration actifs. L’accès EFI
est restreint. Présence de FDRData inconnue. Aucun enrôlement vérifié.

Stock profile preserves the existing Touch Bar, guarded SOCW, CS8409,
BCM43602 and Alpine Ridge work. A different USB configuration is required
for the SEP and private NCM transport. Never rebind the active iBridge,
replace the webcam stack live, or infer biometric support from USB detection.
Neither the S3 lab patch nor its untracked verifier belongs to this branch.

## Décision de sécurité / Safety decision

**GEN 16** — Un redémarrage avec autorisation automatique. Sans sudo, le doigt enregistré a été reconnu puis un autre refusé. Service actif, marqueur root 0600, PAM identique à GEN 15. Aucun test S3 dans cette séquence.

**GEN 16** — On one reboot with automatic approval, the enrolled finger matched and another was rejected without sudo. Service active, root-owned marker mode 0600, PAM unchanged from GEN 15. S3 was not tested in this sequence.

**GEN 15 — 28 décembre 2026.** Après redémarrage et autorisation temporaire, premier essai réussi sans réenrôlement. Texte français et logo confirmés sur la Touch Bar. Le relais a échoué à 152,73 s puis démarré à 156,74 s. L’attente a pris fin à 156,95 s avant le démarrage de fprintd à 157,18 s. Un seul démarrage observé. PAM inchangé.

**GEN 15 — 28 December 2026.** After reboot and manual lab approval, the first verification matched without re-enrollment. The tester confirmed French text and the Touch Bar icon. The relay failed once and recovered before the readiness check completed and fprintd started. The initial failure remains unexplained. One boot observed, PAM unchanged.

**Expérimental, hors du profil général.** GEN 14, USB 2. Après un premier échec du trousseau, le deuxième enrôlement a réussi. Le doigt enregistré a été reconnu une fois et un autre doigt a été refusé une fois. Après redémarrage, la première vérification a échoué et la seconde a réussi sans réenrôlement. Veille et PAM restent à qualifier. Conserver un mot de passe fonctionnel.

**Experimental, outside the default profile.** GEN 14 recorded one successful enrollment on the second attempt, one match and one rejection in the same boot. These trials cannot establish error rates. After reboot the first verification failed and the second matched without enrollment. Sleep and PAM remain untested. Never hot-switch USB configuration.

### Architecture

```mermaid
flowchart TD
  A[Local fprintd tools] -->|D-Bus| B[fprintd with Polkit checks]
  B --> C[libfprint T1 driver]
  C -->|root Unix seqpacket| D[t1-touchid-auth]
  D -->|NCM IPv6 TCP 52032| H
  H --> E[T1 SEP and sensor]
  D --> F[Local protected state and calibration]
  G[t1-keybag-relay] -->|exclusive lease| E
  H[BridgeOS] <-->|NCM 4 and 5, IPv6 link-local TCP 61500| I[t1-xart-storage]
  I --> J[Opaque xART record]
  K[User renderer] -->|separate socket| L[t1-touchbar-hw]
  L --> M[appletbdrm on USB interface 3]
  N[t1_cfgsel before xHCI] --> O[iBridge configuration 2]
  O --- E
  O --- H
  O --- M
```

Le pilote historique pilote les touches en mode HID. Le sélecteur
[t1_cfgsel](../touchid/usb-lab.patch) retire l'alias de chargement automatique
et l'enregistrement de récupération. Il refuse un iBridge déjà énuméré.
Cette vérification ne prouve pas l'absence de course au démarrage. NCM est
limité au modèle et à la configuration 2. Le remplacement de uvcvideo peut
aussi toucher les webcams externes. Le laboratoire exclut le pilote HID
historique et son SOCW. La veille profonde et les autres pilotes restent
sélectionnés. Le changement de pile T1 rend toute attribution d'un effet S3
au seul capteur impossible sans comparaison des trois variantes.

The selector is requested early in the initrd, with a pre-dependency on the
xHCI PCI load path. Display mode replaces the old HID stack and its SOCW hook.
It also replaces the distribution UVC module. Check every camera before use.
The standard kernel's CDC driver may compete for NCM. Verify binding after a
cold boot. Abort and roll back on a mismatch. Never unbind or reset the bridge.

### Sources et preuves / Evidence

Pour fprintd et libfprint, Nix vérifie le contenu extrait avec le hash NAR. Le script portable vérifie les chemins, les bits exécutables et les octets de chaque fichier avant les correctifs. Les SHA-256 des archives GitLab d’origine servent de référence historique. La compression peut varier. T1Bridge reste vérifié sur son archive exacte.

For fprintd and libfprint, Nix checks the extracted NAR hash. Portable builds verify file names, executable flags and contents before patching. The original GitLab archive hashes are retained for provenance. T1Bridge still requires an exact archive match.

The [source manifest](../touchid/sources.json) pins three revisions and archive
SHA-256 digests. [Cargo.lock](../touchid/Cargo.lock) is checked against the archive.
The trust review covers integration boundaries and selected source paths. It is
not an exhaustive independent audit of Rust, C, dependencies or Apple firmware.

* [T1Bridge v0.1.12](https://github.com/standardagents/t1bridge/tree/81cbdf81026a16e02f0bea74735c6b029a8ffae2)
  provides the USB modules, Rust/C services and paired patches. See its
  [release gates](https://github.com/standardagents/t1bridge/blob/81cbdf81026a16e02f0bea74735c6b029a8ffae2/docs/release-gate/v1.md)
  and [trust review](https://github.com/standardagents/t1bridge/blob/81cbdf81026a16e02f0bea74735c6b029a8ffae2/docs/security-review/v1.md).
  The checklist leaves 14,3 enrollment open. A [14,3 report](https://github.com/standardagents/t1bridge/issues/2)
  describes success after restricting an inbound xART rule to the private
  interface and cycling power. This cannot establish success here.
* [Resume issue](https://github.com/standardagents/t1bridge/issues/18) and
  [SOCW observations](https://github.com/standardagents/t1bridge/issues/68)
  concern configurations that need independent verification. Upstream does
  not promise working suspend in the pinned release.
* [Ubuntu port](https://github.com/nonderbe/t1bridge-ubuntu/tree/e0199196f18175a5e38ddb1634133969ce58bd5d)
  reports a 14,2, with login and lock excluded. No hardware evidence for this
  14,3. [Historical inventory](https://github.com/Dunedan/mbp-2016-linux) and
  [T2 Linux](https://github.com/t2linux) do not supply a tested T1 backend here.
* [libfprint](https://gitlab.freedesktop.org/libfprint/libfprint/-/tree/3f1e2817ed01660d0b422a0283effc0e5d3e4b80)
  1.94.100 needs the T1Bridge driver. [fprintd](https://gitlab.freedesktop.org/libfprint/fprintd/-/tree/b54a007ccf58ac0ae074c7151b223f35cbd17306)
  1.94.5 needs its paired duplicate-handling change. Stock support cannot be
  inferred from an iBridge USB ID. See the [device list](https://fprint.freedesktop.org/supported-devices.html).
* Retain MIT notices for T1Bridge userspace and the Ubuntu port if reused.
  Selector and NCM offer MIT or GPL-2.0-only upstream. Use GPL-2.0-only for
  our patched modules and appletbdrm, GPL-2.0-or-later for UVC, LGPL-2.1-or-later
  for libfprint and GPL-2.0-or-later for fprintd. Preserve file notices,
  dependency licenses and matching source when redistributing. No Apple data,
  device credentials or vendor firmware belongs in these packages.

### Frontières de confiance / Trust boundaries

* La capture et la comparaison sont déléguées au SEP d'après l'architecture
  amont. Aucun chemin d'image brute identifié dans l'intégration examinée.
  Des données opaques et métadonnées quittent la T1. Linux conserve sous
  `/var/lib/t1bridge` la calibration, le trousseau, les conteneurs protégés,
  le propriétaire et l'état xART. fprintd peut conserver ses propres données
  sous `/var/lib/fprint`. Traiter ces deux chemins comme sensibles.
* The broker serializes sensor operations. The standard socket checks kernel
  peer credentials and libfprint checks its root peer. Both authentication
  sockets are root-only. Display users only get the separate rendering socket.
  Root, the kernel, systemd, Polkit and the broker remain trusted. End-to-end
  freshness, replay resistance and protection against privileged compromise
  are unproven. An interrupted enrollment may have changed device state.
  Never delete protected state as an error recovery shortcut.
* The NCM guard checks interface, driver, product, USB configuration and
  interface number. NetworkManager must leave it unmanaged. The dedicated
  [nftables table](../touchid/isolation.nft) blocks forwarding, permits neighbor
  discovery, root-only outbound TCP 52032 and inbound xART with return traffic. Review the switch to
  the NixOS nftables backend before testing. The listener binds to the device.
  Check the effective rules and service confinement after boot. No public
  firewall exception, automatic EFI discovery, remote recovery or reset tool.
  Only the NCM helper needs NET_ADMIN and the listener NET_RAW in these two
  services. The root broker has an empty capability set but USB access covers
  the device class. Further confinement and live testing are required.
* Les deux sockets et les services biométriques exigent le marqueur transitoire
  `/run/t1-lab-approved`, manuel par défaut, automatique uniquement sur option. Sa suppression ne termine
  pas les processus déjà actifs. L'activation D-Bus directe hors systemd est
  neutralisée. GDM créait une règle supplémentaire même avec enablePam désactivé.
  Le module déclare donc séparément D-Bus et systemd. La politique Polkit
  limite les requêtes fprintd à la session locale active et refuse le choix
  d'un autre utilisateur. Aucun droit sudo, Polkit, GDM, SDDM ou verrouillage
  par empreinte. Des contrôles d'exécution restent requis.

## Construction et essai / Build and trial

Les commandes suivantes ne démarrent aucun service. Utiliser uniquement un
arbre Git propre sans secrets. The following commands build outputs only.

```bash
# This Nix/libgit2 cannot open local Git SHA-256 repositories directly.
exported=$(mktemp -d)
git archive HEAD | tar -x -C "$exported"
cd "$exported"
python3 touchid/probe.py
nix build --no-link --cores 2 --max-jobs 1 path:.#touchid-{probe,usb,display,tools,import,libfprint,fprintd,portable}
nix flake check --cores 2 --max-jobs 1 path:.
```

Importer les deux modules du flake dans une copie privée de la configuration.
Import both modules into a private copy. Start with the probe only.

```nix
{
  imports = [ mbp143.nixosModules.base mbp143.nixosModules.touchid ];
  hardware.macbookpro143 = {
    enable = true;
    touchId = {
      enable = true;
      bootLab = false;
      biometrics = false;
      rendererUsers = [];
    };
  };
}
```

* **probe** ajoute seulement `mbp143-touchid-probe`. No T1 service changes.
* **display** nécessite Linux 6.18.70, `experimentalAcknowledged = true`,
  `touchId.bootLab = true`, `touchbar.enable = false` et
  `touchbar.socwResume = false`. Ajouter uniquement le compte graphique voulu
  à `touchId.rendererUsers`. No automatic user membership or biometric broker.
* **biometric** ajoute `touchId.biometrics = true`. The transient approval
  marker is absent by default. Never enable the distribution fprintd module
  in this trial. Inspect the built system and keep the password path intact.

Le [constructeur de référence](../touchid/reference.nix) attend le flake privé
GEN 11 immuable déjà sauvegardé, avec son module FEM. Il réutilise exactement
le paquet Wi-Fi de référence. Les chemins locaux ne sont pas publiés.
For the reference machine only, set T1_REFERENCE to the preserved flake
source in the store, not to the running system output. Run as the intended
desktop user. Do not select a boot generation using this example.

```bash
export T1_STAGE=display
: "${T1_REFERENCE:?missing preserved reference flake}"
export T1_REFERENCE
candidate=$(nix build --impure --no-link --print-out-paths --expr '
  (import ./touchid/reference.nix {
    project = builtins.getFlake ("path:" + toString ./.);
    reference = builtins.toPath (builtins.getEnv "T1_REFERENCE");
    stage = builtins.getEnv "T1_STAGE";
    rendererUsers = [ (builtins.getEnv "USER") ];
  }).config.system.build.toplevel')
bash touchid/verify-system.sh /run/current-system "$candidate" "$T1_STAGE"
```

### Debian, Ubuntu, Fedora, Arch Linux

Construire sans privilège dans un répertoire privé vide. Les noms de paquets
varient selon la distribution. Use Python with tarfile data filters, Rust
1.88 or later, Cargo, Kbuild headers for the exact release, GCC, GNU Make,
binutils, kmod, patch, pkg-config, Meson, Ninja, gettext, GLib tools, D-Bus,
Polkit, systemd/udev, DRM, libinput, xkbcommon, liblzma, GUsb, pixman,
Cairo, GUdev and OpenSSL development files. The trial is restricted to
6.18.70 with optional distribution suffix. No claim for other releases.

| Distribution | Outillage de départ / Starting toolchain | Initramfs after approved packaging |
|---|---|---|
| Debian, Ubuntu | build-essential, linux-headers matching KVER, development packages ending in -dev | initramfs-tools, update-initramfs |
| Fedora | gcc, make, kernel-devel matching KVER, library packages ending in -devel | dracut |
| Arch Linux | base-devel, matching linux-headers or linux-lts-headers, development libraries | mkinitcpio |

```bash
root=$(mktemp -d)
python3 touchid/prepare.py --fetch "$root/cache" "$root/work"
(cd "$root/work/t1bridge" && cargo fetch --locked)
KVER=$(uname -r) KDIR="/lib/modules/$(uname -r)/build" JOBS=2 \
  bash touchid/build.sh "$root/work" "$root/package"
```

For offline use, prefill Cargo's cache and the three archives named
`t1bridge.tar.gz`, `libfprint.tar.gz`, `fprintd.tar.gz`. Omit `--fetch` and
the cargo fetch step. The portable check runs the same scripts in a clean
build sandbox. The resulting directory is packaging input, not a tar overlay.
Create a distribution package with conflicts for both stock fingerprint
packages. Review library paths and usr-merge. Do not overwrite system files.
Keep kernel modules separate under updates, sign using the distribution's
trusted workflow, prepare depmod and initramfs hooks for that release, load
the selector before xHCI and exclude legacy HID. Check module resolution.
Apply the dedicated nftables table with equivalent default firewall policy
and NCM management exclusions before permitting any biometric service.
A standalone staged directory does not install firewall rules. Do not install
the biometric package on a system where the distribution enables PAM or GDM
fingerprint automatically. No distribution installation was attempted.

Pour revenir en arrière, redémarrer sur la génération NixOS conservée ou sur
le noyau de secours, puis retirer le profil de test. Hors NixOS, restaurer les
deux paquets de distribution ensemble, retirer les modules externes et règles
du paquet, reconstruire depmod et l'initramfs du noyau concerné. Préserver
les données protégées. Ne jamais retirer un pilote T1 à chaud.

## Qualification et restauration / Qualification and rollback

1. **Avant démarrage / Before boot.** Contrôler hors ligne les modules, les
   certificats associés, l'absence de changement PAM et la sélection du
   noyau. `touchid/preflight.sh` compare en lecture seule les fichiers EFI
   des générations 10 et 11 et vérifie les métadonnées de FDRData. La variante
   privée conserve trois entrées systemd-boot, y compris la nouvelle. GEN 7
   reste un profil Nix et quitterait le menu. Aucune collecte de déchets.
   XZ CRC32 réduit l'initrd sans retirer le microcode. Réserver une marge
   pour les autres écritures et vérifier le menu de secours. Ne jamais
   activer à chaud. Do not boot without explicit approval and an independent
   password login path. If recovery is needed, select generation 11 in the
   boot menu, verify the familiar HID stack and stop the trial.
2. **Affichage seul / Display only.** Check the descriptor report, display,
   Fn and media keys, webcam, internal keyboard, trackpad, AMD, external
   monitors, USB-C and Thunderbolt. Check the private NCM driver and that
   there is no DHCP or default route. Confirm the standard password works.
   Abort if the sensor stack starts or if a legacy driver is attached.
3. **Calibration.** Le [guide amont](https://github.com/standardagents/t1bridge/blob/81cbdf81026a16e02f0bea74735c6b029a8ffae2/docs/setup.md)
   requiert le fichier FDRData de cette machine. Sa présence ne valide pas
   son contenu. Utiliser uniquement une sauvegarde privée légitime de cette
   EFI. Si elle manque, vérifier les sauvegardes antérieures. L'amont évoque
   un démarrage complet de macOS après restauration, opération potentiellement
   destructive, hors de cette procédure. Aucune copie d'une autre machine.
   The separate `touchid-import` output exposes only
   `libexec/t1-import-backup` with one absolute backup **directory** containing
   the EFI subtree. It needs the live T1 association and writes protected
   host state. Do not run until explicitly approved. Never put the backup
   in source control, the Nix store, an issue or a diagnostic capture.
4. **Biométrie supervisée / Supervised biometrics.** After a separately
   approved cold boot, verify effective nftables input, output and forwarding
   rules, NCM identity and Polkit policy. Check that the broker cannot start
   without the approval marker. After permission for a state-changing test,
   the administrator would create the root-owned marker for this boot and
   start fprintd with its dependencies. Check xART and keybag readiness.
   Test `fprintd-list "$USER"`, then `fprintd-enroll` and `fprintd-verify`
   with the owner present. Reject an unknown finger and test timeout and
   cancellation. Stop on any unexpected acceptance. Test persistence after
   reboot and cold power-off **before** an explicitly approved
   `fprintd-delete "$USER"` on the test account. Listing and verification
   must then show no enrollment. Do not publish outputs. Never delete
   protected state manually. End the trial by returning to the baseline.
5. **S3.** Pour chaque variante, même chargeur, même port et même mode
   `deep`. Créer une capture privée avec
   `python3 touchid/sleep-check.py before "$root/before"`, effectuer un seul
   cycle autorisé sous surveillance, puis exécuter
   `python3 touchid/sleep-check.py after "$root/before"`. Utiliser un fichier
   neuf par cycle. Confirmer dans le journal noyau l'entrée deep, S3 et
   la reprise. Ces mesures n'attribuent pas la cause du réveil. The script
   does not request sleep. Only compare snapshots within the same boot.
   Check the success delta, manual wake source, T1 bindings, private link,
   service state and an actual verification after wake. Repeat on battery
   and AC through 1, 3, 5, 10 and 20 cycles only if stable. Stop on early
   wake, loss of a device, timeout, WARN or Oops. The optional battery
   estimate needs energy_now, 30 minutes or more and uninterrupted battery
   operation. It includes transition overhead.

| Contrôle / Check | Résultat local / Local result |
|---|---|
| 05ac:8600, HID et webcam | Configuration 1 détectée, configuration 2 annoncée / descriptors only |
| Sélecteur, NCM, DRM, UVC | Kbuild 6.18.70, vermagic, résolution updates et certificats vérifiés / never loaded |
| Courtier, outils, import hors ligne | Compilation réussie, 401 tests de bibliothèque Rust, argument relatif refusé / automatic calibration import succeeded on GEN 14, nonempty file checked |
| libfprint, fprintd | Test de protocole réussi, liaison ELF vérifiée, suite fprintd non exécutée / no live D-Bus tests |
| NixOS et portabilité | Trois variantes construites, PAM identique. Kbuild, Cargo et Meson testés sous Nix / no other distro boot |
| Terminal et session | sudo, Polkit biométrique, login, GNOME et KDE exclus / password fallback under failure untested |
| Reconnaissance et rejet | GEN 16 sans sudo et GEN 15 avec autorisation manuelle, verify-match puis verify-no-match après redémarrage. GEN 14, verify-match ×1, verify-no-match ×1. Persistance observée au deuxième essai après redémarrage, suppression non testée |
| Veille, réveil, consommation et périphériques | Aucune validation physique T1Bridge / baseline AC wake issue remains open |

## GEN 12 et commandes GNOME / Desktop controls

Le tactile fonctionnait, mais les commandes audio étaient absentes. Le
service de rendu actif ne disposait pas de fournisseur de bureau. Dans
T1Bridge, la capacité AUDIO conditionne ces boutons et LEVEL_FEEDBACK
déclenche les indications de niveau. Le profil de référence active
`hardware.macbookpro143.touchId.gnomeControls` uniquement en mode laboratoire.
Le fournisseur fonctionne sous le compte graphique et utilise wpctl. La
luminosité reste commandée par le service matériel. Les changements de
politique de veille de l’écran du port Ubuntu ne sont pas repris.

The [GNOME adapter](../touchid/gnome/provider) and optional Shell extension
are adapted from [the MIT Ubuntu port](https://github.com/nonderbe/t1bridge-ubuntu/tree/e0199196f18175a5e38ddb1634133969ce58bd5d/files).
The local Shell 51.1 resources still provide the four-argument showAll API.
The extension is packaged but not automatically enabled. After approving
the desktop change, enable it as the graphical user with
`gnome-extensions enable t1bridge-osd@t1bridge-ubuntu`. Disable it with
`gnome-extensions disable t1bridge-osd@t1bridge-ubuntu`. It only draws
allowlisted icons and bounded levels. It cannot change the sink or perform
authentication. Test the buttons separately from the on-screen feedback.
No GNOME extension is required for fingerprint verification.

Trois lectures du fournisseur compilé ont réussi en moins de 35 ms chacune.
GEN 13 : boutons volume, jauges et son de progression confirmés par l’utilisateur avec le fournisseur GTK3 c3d0f89 en session. GEN 14 : premier enrôlement physique réussi au deuxième essai. Reconnaissance et rejet confirmés une fois, persistance confirmée au deuxième essai.

## Import automatique NixOS / Automatic calibration

Dans le profil biométrique uniquement, le service `mbp143-t1-calibration`
vérifie au démarrage le modèle, le montage FAT de /boot et le pilote NCM
en configuration 2. Il importe le fichier FDRData local si la calibration
est absente. La lecture utilise uniquement le lien privé IPv6 vers la T1 (TCP 52032), avec /boot en lecture seule
dans le service. Aucun enrôlement automatique. Désactivation possible avec
`hardware.macbookpro143.touchId.autoImport = false;`.

The biometric profile alone enables this one-shot service. It skips an
existing calibration, never scans other disks and never recovers data
online. Missing EFI data or an unavailable bridge leaves Touch ID unready.
Check `systemctl status mbp143-t1-calibration` locally. Never publish
device data or delete existing state to force a retry. PAM and the
temporary approval gate are unchanged. GEN 13 predates this service.

### Langue de la Touch Bar et reprise du relais / Locale and relay readiness

Le gestionnaire et la barre suivent LC_ALL, LC_MESSAGES puis LANG, avec préférence LANGUAGE pour les sessions traduites. C.UTF-8 laisse la priorité à la langue du bureau.
Exemples pour une session française : « Utilisez Touch ID », « Réessayez »
et « Validé ». Les autres langues conservent le texte anglais. Recréer les
masques avec ImageMagick 7 et DejaVu Sans 2.37 via
`bash touchid/localize.sh touchid/fr "$(fc-match -f '%{file}' 'DejaVu Sans')"`.
Les fichiers gray sont uniquement des glyphes typographiques.

On GEN 14 the first verification failed before the existing keybag relay
recovered. The second matched without re-enrollment. The NixOS candidate
gates fprintd startup on relay readiness for an existing keybag, polling
for up to ten seconds without retrying fingerprint operations. First enrollment
skips this check. The initial relay failure itself remains unexplained.

### GEN 16 — autorisation facultative / optional approval

Le doigt non enregistré a ensuite été refusé une fois sur GEN 15.
Dans le profil expérimental avec biometrics, ajouter uniquement après
enrôlement volontaire et acceptation du risque lié aux requêtes locales

```nix
hardware.macbookpro143.touchId.autoApproveExisting = true;
```

Au démarrage, mbp143-t1-approve exige le modèle attendu, le réseau T1,
nftables et deux fichiers non vides (calibration et trousseau). Ces contrôles
ne valident pas leur contenu. Le marqueur autorise les opérations fprintd
selon Polkit, y compris celles autres que la vérification. Aucun doigt
n’est inscrit automatiquement. Tester après démarrage avec
`fprintd-verify -f right-index-finger`. Pour revenir au mode manuel,
retirer l’option et redémarrer sur cette configuration. PAM reste exclu.

GEN 15 rejected one unenrolled finger after the successful match.
The opt-in above is a feature tested on one GEN 16 boot for already enrolled
lab systems. It permits on-demand fprintd operations subject to Polkit,
including management requests. It checks model, T1 networking, nftables
and nonempty calibration and keybag files, without validating contents.
It never initiates enrollment or enables PAM. Remove the option and boot
that configuration to restore manual approval.

### PAM — essais isolés / isolated checks

`nix build --no-link path:.#checks.x86_64-linux.touchid-pam-failure`

Le programme `touchid/pam-failure.c` utilise pam_start_confdir dans une
dérivation privée avec le module pam_fprintd standard de nixpkgs. Bus
inaccessible puis bus privé sans fprintd, les deux essais ont atteint le
témoin pam_exec puis refusé l’accès (PAM_AUTH_ERR). Le témoin échoue
volontairement. Aucun mot de passe, lecteur ou service PAM actif utilisé.
Tester séparément le secours réel et la liaison entre demande et utilisateur
avant toute activation. Une invite sudo pourrait être déclenchée par un autre
processus de la session. Ne pas approuver une demande inattendue.

Both failure cases reached the next module and denied access. The failing
marker checks control flow only. This does not validate password recovery,
a live broker crash, request attribution, replay resistance or desktop lock.
The test stack must never be installed. The biometric profile still rejects
PAM activation. See the [upstream review](https://github.com/standardagents/t1bridge/blob/81cbdf81026a16e02f0bea74735c6b029a8ffae2/docs/security-review/v1.md).

### Premier usage et plusieurs doigts / First use and multiple fingers

Dans le module expérimental du flake, avec bootLab et biometrics déjà
configurés, choisir un compte local normal déclaré dans NixOS. Remplacer
l’exemple par le nom du compte. Cette option remplace autoApproveExisting.

```nix
hardware.macbookpro143.touchId = {
  enrollmentUser = "alice";
  autoApproveExisting = false;
};
```

Le minuteur demande l’autorisation après 25 s et attend un import en cours.
La calibration est obligatoire, le trousseau peut manquer avant la première
inscription. Sa présence ne donne pas le nombre de doigts. La règle Polkit
limite les demandes à la session locale active du compte désigné et impose
une confirmation administrateur pour la gestion. PAM reste inchangé.

Use this opt-in only with a declared normal local account in the biometric
lab. The timer waits for any ongoing import. Calibration is mandatory.
The keybag can be absent on first use. Only the named active local account
may request operations under the supplied policy. Management requires
administrator authentication. No automatic enrollment or PAM changes.

| État / State | Action volontaire / Explicit action |
|---|---|
| 0 | Conserver le mot de passe / Keep password login. Use `fprintd-enroll -f right-index-finger` to opt in. |
| 1 | `fprintd-verify -f right-index-finger` |
| 2–3 | `fprintd-list "$USER"` puis / then `fprintd-verify -f left-index-finger` for an enrolled left index. |
| Dernier doigt supprimé / Last finger removed | Revenir au cas 0. Ne pas supprimer le trousseau / Return to 0. Keep the keybag intact. |
| Erreur de service / Service error | Ne pas réinscrire automatiquement / Never infer an empty list or re-enroll on error. |

[Upstream](https://github.com/standardagents/t1bridge/blob/81cbdf81026a16e02f0bea74735c6b029a8ffae2/README.md)
reports up to three fingers for one Linux owner. One tested locally on GEN 16.
First enrollment under this new policy, multiple fingers and deletion remain
untested. Changing the option does not transfer ownership.

### Secours pam_unix / Password fallback

```sh
out=$(nix build --no-link --print-out-paths path:.#touchid-password-test) &&
  "$out/bin/touchid-password-test"
```

Exécuter sans sudo avec les espaces de noms utilisateur disponibles.
Deux séries isolées réussies avec pam_fprintd sans bus puis pam_unix.
Mot de passe fictif incorrect et vide refusés, correct accepté.
The disposable Bubblewrap namespace uses synthetic passwd and shadow files
and the Nix Store unix_chkpwd helper. Two runs returned PAM codes 7, 0, 7.
This does not test live sudo, desktop login or the no-finger D-Bus response.

### Gestion de Touch ID / Touch ID Manager

Depuis la session graphique normale de la machine déjà configurée, sans sudo

```sh
nix run path:.#touchid-manager
```

Le profil biométrique ajoute aussi « Gestion de Touch ID » au menu des
applications. Choisir le doigt sur la main gauche ou droite. Une coche
indique une inscription rapportée par fprintd. Une liste indisponible
bloque les actions. Une suppression demande confirmation et appelle
uniquement DeleteEnrolledFinger pour ce doigt. Après une erreur, actualiser
avant de décider de réessayer. Ne jamais effacer les fichiers du trousseau.

L’onglet PAM lit les règles auth directes dans /etc/pam.d. Une inclusion
demande une analyse supplémentaire. Les cases créent un brouillon JSON
copiable, sans effet sur la machine. Elles ne prouvent ni l’autorisation
effective ni l’existence d’un chemin de secours. Aucun nom de doigt n’est
copié dans ce brouillon. Ne pas installer le brouillon comme règle PAM.

On other Linux desktops install Python 3, PyGObject, GTK 3 introspection,
a compatible fprintd service and clients, and a session Polkit agent.
Run `python3 touchid/manager/main.py` as the desktop user. The app uses
the default fprintd reader. Use only with T1 as the default reader.
It requests individual enrollments, verification and confirmed single
deletion. Checkmarks reflect fprintd's list, never fingerprint images.
The PAM page reads direct rules and copies a non-executable policy draft.
No changes to PAM or authentication permissions are applied.

Widget checks ran under Xvfb without a system bus. Zero through three
enrollments, unavailable state and cancellation were tested as UI states.
This does not validate real enrollment, deletion, GNOME or Plasma.

### Gestionnaire 0.2.0 / Manager 0.2.0

Poser le doigt sur le capteur sans enfoncer le bouton d’alimentation.
Après autorisation, la barre suit EnrollStatus et num-enroll-stages
pendant la réservation du lecteur. Une lecture à refaire ne compte pas.
Le gestionnaire confirme la fin seulement après enroll-completed et
relecture de la liste. Une veille peut interrompre l’opération. Actualiser
avant de recommencer. Une annulation ne garantit pas un retour en arrière
si le lecteur a déjà terminé. Le français suit la langue des messages,
avec repli sur LANG pour les lanceurs qui imposent C.UTF-8.

Touch the sensor lightly without depressing the power button. The app
uses fprintd stage events, not elapsed time. Retries do not advance the
bar. Completion requires confirmation in the enrolled list. Cancellation
may have to wait for an authorization dialog. After sleep, refresh before
retrying. A connected DRM output is insufficient evidence of visible pixels.

### S3 — écran noir malgré deux réponses / dark panel despite two replies

GEN 16, MacBookPro14,3, Linux 6.18.70. Après S3 la relance des deux
services n’a pas rallumé la barre. Deux mises à jour acquittées, zéro
erreur pendant la fenêtre observée. Le tampon du rendu contenait des
pixels non noirs lors d’un contrôle séparé. Cela ne prouve ni le contenu
des deux transferts ni l’illumination de la dalle. Le mode éteint persistant
est une hypothèse. La perte du lecteur reste à vérifier indépendamment.

Le pilote épinglé éteint le panneau avant veille. Sa réinitialisation USB
ne rétablit pas explicitement le mode allumé. Option expérimentale dans
le profil T1Bridge, désactivée par défaut, sans SOCW ni modification PAM

```nix
hardware.macbookpro143.touchId.wakeDisplay = true;
```

[Upstream discussion](https://github.com/standardagents/t1bridge/issues/18)
distinguishes S3 from s2idle. [PR 47](https://github.com/standardagents/t1bridge/pull/47)
at d43d2c52d965ce0ee495e311a6cf982ab6cc9b4f supplies the kernel hunks
and synthetic tests in touchid/display-wake.patch. The local variant treats
short USB writes as errors. It requests display power at probe and after
rearm. A failed wake request warns without requesting reprobe.
[PR 49](https://github.com/standardagents/t1bridge/pull/49) is an alternative
tested on s2idle. Do not stack them. Neither establishes S3 recovery here.

For standalone testing from the prepared pinned T1Bridge source root,
apply the patch with `patch --forward --fuzz=0 -p1 < /path/to/display-wake.patch`
and run `make -C kernel/appletbdrm-t1 test` before the normal Kbuild steps.
First check visible controls at boot, then an attended deep cycle with
no enrollment running. Check lighting, touch and verification independently.
If dark, run `bash qualification/touchbar-frames.sh --trace` as desktop user.
Boot the previous generation to roll back. Never hot-rebind the device.

### GEN 17 — comparaison S3 / S3 comparison

Trois démarrages de GEN 17 avec un cycle deep chacun. Écran noir signalé
sur batterie et secteur, après réveil manuel et automatique. Sur deux
démarrages, le premier démarrage de fprintd intervient après la sortie
de veille. Les profils PAM de GEN 15 à GEN 17 sont identiques, sans
pam_fprintd. Une tentative GNOME a trouvé gdm-fingerprint absent.
Les modules t1_cfgsel et apple_t1_ncm décompressés sont identiques entre
GEN 16 et GEN 17. Le changement appletbdrm ne suffit pas. GEN 16 était
déjà affectée. Aucun cycle GEN 15 retrouvé dans les journaux consultés.
Ces données ne datent pas précisément la régression.

GEN 11 used HID with paired SOCW. T1Bridge changes both the USB layout and
the power path. GEN 17 failed despite the panel wake request. The next
experiment keeps the GEN 17 display driver, USB configuration 2 and PAM.
It adds acpi_call and a guarded pair around systemd-suspend only. The new
option hardware.macbookpro143.touchId.experimentalSocw defaults to false.
Keep legacy touchbar.enable and touchbar.socwResume disabled. Never mix
the two stacks. The hook checks DMI, kernel, deep, ASOC path, T1 modules
and NCM before the pre call. The post call requires the same invocation.
Unit tests substitute a fake ACPI endpoint. They cannot validate firmware.

Risque de gel signalé sur ce modèle dans la discussion T1Bridge #18.
Ne pas activer sans accord et sauvegarde des travaux. Aucun test non
surveillé. Si le démarrage échoue, revenir à GEN 17 dans systemd-boot.
Si la reprise échoue, ne pas répéter les appels ACPI. Même en cas de
succès, vérifier séparément affichage, tactile, reconnaissance et réseau.

Firmware lockup has been reported. Obtain explicit consent and save work
before testing. Use GEN 17 as boot fallback. Do not retry firmware calls
after failure. This experiment does not address the initial wake source.

### GEN 18 — déverrouillage GNOME / GNOME unlock

Barre visible après S3 sur secteur et batterie selon les essais rapportés.
Réveil spontané sur secteur toujours présent. Sur batterie, le verrouillage
a empêché la saisie du mot de passe. GNOME demandait gdm-fingerprint,
absent par conception du profil biométrique. La candidate impose dans
les profils dconf user et gdm le mot de passe et désactive la proposition
biométrique GNOME. Le gestionnaire fprintd reste disponible. Vérifier
d’abord la saisie au verrouillage manuel sans suspension.

The lab exposes fprintd but does not install a fingerprint PAM service.
The candidate locks both GNOME settings in the greeter and session profiles.
Run bash touchid/check-gdm.sh with the built system and the GDM compiled
schema directory. The offline check verifies effective values and locks.
Physical password unlock remains unverified. A final suspend entry without
a matching exit in the previous journal is not counted as a successful cycle.

### GEN 19 — validation GNOME / GNOME validation

Gestionnaire 0.2.0, deuxième inscription réussie avec progression visible.
Le doigt attendu a été reconnu et un autre refusé. Deux empreintes
recensées par fprintd. Suppression individuelle confirmée, puis vérification réussie du doigt restant.

The tester confirmed a second enrollment with visible progress, a match
and a rejection in the GNOME app. A read-only fprintd query confirmed
two entries. After single deletion, only the expected entry remained and the tester verified it successfully.

### Licence du gestionnaire / Manager license

Le gestionnaire graphique est distribué sous [GPL-2.0-or-later](../LICENSES/GPL-2.0-or-later.txt),
par choix du projet pour s’aligner sur fprintd. Il communique avec le service
par D-Bus et utilise son client de vérification. Les versions antérieures
publiées sous MIT conservent leurs permissions. Voir [les attributions](../LICENSES.md).

The GTK manager uses GPL-2.0-or-later by project choice, matching fprintd.
The separate libfprint library uses LGPL-2.1-or-later. T1Bridge userspace
retains its MIT license. This change does not relicense upstream components.

### sudo expérimental / Experimental sudo

GEN 19 reste la référence de secours sans biométrie PAM. Pour une
qualification isolée, exécuter `nix run path:.#touchid-reader-test` sans
sudo, une fois avec le doigt inscrit puis avec un autre. Le programme
utilise une configuration PAM privée et ne demande jamais de mot de passe.
Il ne peut pas lancer de commande ni ouvrir une session. Seul le résultat
de la vérification est testé, pas le contexte privilégié de sudo.

Dans le profil biométrique, après validation volontaire uniquement

```nix
hardware.macbookpro143.touchId = {
  enrollmentUser = "alice"; # compte local déclaré / declared local account
  autoApproveExisting = false;
  pam.sudo = true;
};
```

Le contrôle du compte précède pam_fprintd. Les autres comptes sautent
la règle biométrique. Un essai, dix secondes par défaut pour la lecture, puis les
règles Unix habituelles si la vérification ne réussit pas. Les délais de
démarrage du service peuvent s’ajouter. Le choix est séquentiel. Ne jamais
poser le doigt pour une demande inattendue. Une empreinte ne lie pas
la commande affichée à la demande. GDM reste au mot de passe. Le service
PAM de Polkit reste inchangé. Le mode enrollmentUser restreint les actions
fprintd et demande une autorisation administrateur pour la gestion.

The default is off. Keep a working password and the previous generation.
Before installation, compare /etc/pam.d and confirm only sudo differs.
A successful fingerprint may authorize a privileged command. Never approve
unsolicited prompts. The default ten-second scan timeout excludes service startup.
The private reader test grants no access. Check actual sudo only after
explicit approval, with a separate recovery session. Use `sudo -k -v`
for each independent trial. Verify a match, a rejection followed by password,
and a timeout followed by password. Do not remove the last enrollment to
test fallback. Boot GEN 19 to roll back on the reference machine.

Negative tests exercise missing D-Bus, missing service, no devices, an empty
list, a no-prints error and an occupied device. They cannot return a biometric
match. The generated sudo fixture was tested in Bubblewrap without a bus
with valid, invalid and empty disposable passwords. This is not a hardware
or privileged sudo acceptance test.

### Qualification du secours / Password fallback qualification

GEN 19, lecteur réel et configuration PAM privée. Doigt inscrit accepté
(PAM_SUCCESS, 0), autre doigt refusé (PAM_MAXTRIES, 11). Ce dernier code
termine le test privé qui ne comporte aucune étape de mot de passe.

| Configuration | Comportement attendu / Expected behavior |
|---|---|
| pam.sudo = false (défaut / default) | Pile sudo inchangée / Unmodified sudo stack |
| Activé, aucune empreinte / Enabled, no prints | Consultation de la liste puis mot de passe sans scan / Query then password without a scan |
| Activé, empreinte inscrite / Enabled, enrolled | Un essai puis mot de passe si échec / One attempt then password on failure |

A negative-only fixture returned PAM_MAXTRIES in the generated disposable
sudo stack. Each case reached one password prompt. The correct disposable
password succeeded, incorrect and empty passwords failed. The private
D-Bus empty-list test reached fallback without claiming the device.
No live sudo authentication was tested.

### Polkit expérimental / Experimental Polkit

Dans le même profil avec enrollmentUser, pam.polkit et pam.sudo sont
deux options indépendantes et désactivées par défaut. Le réglage
`hardware.macbookpro143.touchId.pam.polkit = true;` ajoute le contrôle
du compte et pam_fprintd à polkit-1. Il ne modifie pas les décisions
d’autorisation des actions. Les demandes d’authentification administrateur
peuvent inclure la gestion des empreintes. Conserver pam.polkit désactivé
pour garder cette authentification au mot de passe seul. Le nom contrôlé
est celui du compte authentifié, pas nécessairement celui du demandeur.
Ne jamais valider une demande inattendue. Un seul essai précède le secours
Unix. Le comportement de l’agent graphique doit être vérifié physiquement.

Both switches default to false. The Polkit option applies to the whole
polkit-1 PAM service, including possible approval of fingerprint management.
The administrator being authenticated may differ from the requesting user.
This option cannot limit fingerprint acceptance to selected Polkit actions.
Keep it off for password-only administrative prompts. No change to GDM or
lock-screen PAM. Check a harmless interactive request with
`pkexec /run/current-system/sw/bin/id -u` only after opting in. A cached
authorization does not test the reader. Never share raw authentication logs.
Boot the previous password-only generation if the agent or fallback fails.

### Invite générique / Generic authentication prompt

La candidate après GEN 20 réutilise la traduction de fprintd pour sudo et
les demandes Polkit de GNOME. « Placez votre doigt sur le lecteur
d’empreintes » ne précise ni main ni doigt. La sélection des doigts dans
le gestionnaire reste explicite. Le verrouillage et GDM restent au mot de
passe. Les traductions de PAM dépendent de la locale du processus appelant.

The optional PAM client uses “Place your finger on the fingerprint reader”.
Only the prompt changes. Finger selection and verification remain in
fprintd. For non-Nix builds, apply touchid/pam-generic-prompt.patch with
`patch --forward --fuzz=0 -p1` from the pinned fprintd source root before
building the PAM client. The daemon and client tools do not require this
patch. No fingerprint images or identifiers are needed for translation.

### Après GEN 21 / After GEN 21

Le délai de lecture passe de 5 à 10 secondes. Le réglage suivant accepte
de 1 à 30 secondes. Il ne modifie ni le délai des dialogues de bureau ni
le temps nécessaire pour démarrer le service.

```nix
hardware.macbookpro143.touchId.pam.timeoutSeconds = 10;
```

Deux textes sont distincts. La description de l’action pkexec vient
de la politique Polkit. Les consignes biométriques viennent de fprintd.
La traduction de l’action est ajoutée uniquement si elle manque. La locale
des messages PAM est appliquée au thread polkit-1 pendant la vérification.
Les boîtes de dialogue des applications tierces peuvent avoir leurs propres
traductions. Une sortie 0 de pkexec ne suffit pas à valider le capteur.

The scan timeout defaults to 10 seconds, with a single attempt before
password fallback. The policy overlay supplies missing French labels for
org.freedesktop.policykit.exec without changing authorizations. For the
PAM client apply pam-polkit-locale.patch after pam-generic-prompt.patch.
Only polkit-1 uses the thread-local message locale. Test both a fresh
prompt and a timeout in a real desktop session. Avoid cached approvals.

### GEN 22 — résultats / Results

Sur le MacBookPro14,3, la personne ayant réalisé les essais a confirmé
l’invite française dans GNOME avec pkexec et la reconnaissance par sudo
après une attente demandée d’environ 7 secondes. Le délai configuré est
de 10 secondes. Le seuil exact d’expiration n’a pas été chronométré.

The tester confirmed the French GNOME prompt with pkexec and a successful
delayed sudo scan. The requested wait was about seven seconds. The configured
timeout is ten seconds. Its exact cutoff was not measured. Polkit returned
both French and English action text over D-Bus. GNOME login and unlock
remain password-only.

### Déverrouillage GNOME expérimental / Experimental GNOME unlock

Sur le profil biométrique géré avec GDM et dconf, ajouter uniquement
`hardware.macbookpro143.touchId.pam.screenLock = true;`. Option désactivée
par défaut. Le profil utilisateur propose les deux méthodes, celui de
l’écran de connexion conserve le mot de passe seul. Le réglage utilisateur
est commun aux comptes. Seul le compte désigné par `enrollmentUser` peut
passer le contrôle PAM biométrique. Le service séparé refuse la création
de session et le changement de mot de passe. Aucun changement de veille.

GEN 23 a démarré sur le MacBookPro14,3. Après Super+L, les deux déverrouillages
par mot de passe et par empreinte ont réussi avec une invite en français.
L’expiration, un compte sans empreinte et
la reprise S3 restent à vérifier sur cette génération. Les profils et fichiers PAM ont été contrôlés
avec `bash touchid/check-gdm.sh SYSTEM SCHEMA_DIR unlock`. Les contrôles
statiques ne démontrent pas le comportement de GNOME. Sans veille, vérifier
la connexion par mot de passe puis verrouiller avec Super+L. Tester d’abord
la saisie immédiate du mot de passe sans toucher le capteur, puis le bon
doigt, un autre doigt et l’expiration sur des verrouillages séparés.
Vérifier aussi un compte sans empreinte. En cas de blocage, revenir à
GEN 22 depuis systemd-boot. Désactiver l’option pour la prochaine construction.

On the managed biometric profile with GDM and dconf, opt in with the setting
above. The user profile enables parallel password and fingerprint prompts
for unlock. The greeter stays password-only. The user setting is shared
across accounts. Only the configured enrollment account may use the separate
biometric PAM service, which denies session creation and password changes.
Sleep settings are unchanged. The system built and the generated profiles
and PAM files passed inspection. On GEN 23 the tester confirmed
password and fingerprint unlock after Super+L with a French prompt on the
MacBookPro14,3. Timeout, an account without fingerprints and
unlock after S3 remain unverified on this generation. Sign in
with a password and use Super+L without suspending. Try immediate password
entry first, then separate locks for a match, a different finger and timeout.
Check a non-enrolled account too. If blocked, boot the known working
GEN 22 entry on the reference machine and disable the option before rebuilding.

## GNOME Touch ID

Sur GEN 23, le testeur a confirmé le refus d’un doigt non inscrit puis
le secours par mot de passe. Il a observé trois tentatives dans GNOME.
Le module PAM demande un essai par appel et un délai de 10 secondes.
Le nombre de conversations relancées par GNOME ne constitue pas un
verrouillage garanti par empreinte. L’expiration reste à tester sur GNOME.

### Installation depuis main

`--full`, `nixosModules.full` et `nixosModules.default` sélectionnent les
réglages GNOME de GEN 23 avec affichage GDM et préchargement ultérieurs. Le profil active T1Bridge, l’import local de la
calibration, sudo, Polkit et le déverrouillage par empreinte. La connexion
initiale reste au mot de passe. Conserver un mot de passe fonctionnel.
L’inscription est volontaire et ne se fait jamais pendant l’installation.

Depuis une copie propre de cette branche avec son verrou Nix, préparer la
cible montée sur /mnt. Monter l’EFI originale sur /mnt/boot avec les fichiers
Apple combined.memboot et FDRData. Utiliser Linux 6.18.70 et déclarer un
compte normal avec mot de passe. Adapter le pays et conserver les options
NVRAM locales si nécessaires. La commande prépare les fichiers sans installer.

```bash
sudo nix --extra-experimental-features 'nix-command flakes' run path:.#bootstrap -- \
  --root /mnt --full --country FR
```

Le seul compte normal déclaré est sélectionné automatiquement. Avec plusieurs
comptes, ajouter `--gnome-touchid alice` en remplaçant alice par le compte
choisi ou définir `hardware.macbookpro143.touchId.enrollmentUser`. Sans
compte éligible, la construction échoue. Pour migrer, retirer les anciennes
options HID et SOCW. Pour garder le profil minimal, importer uniquement
`nixosModules.base`. Les options `hardware.macbookpro143.touchId.pam.sudo`,
`pam.polkit` et `pam.screenLock` peuvent être désactivées séparément.

### Inscription sous GNOME

Après connexion, ouvrir **Gestion de Touch ID** depuis Activités ou lancer
`mbp143-touchid`. Choisir un doigt, cliquer sur **Inscrire** et autoriser
la demande avec le mot de passe. Poser puis soulever le doigt à chaque étape
sans enfoncer le bouton d’alimentation. Attendre **Inscription terminée**,
puis utiliser **Vérifier**. **Actualiser** affiche les doigts inscrits.
**Supprimer** retire le doigt sélectionné. Conserver le mot de passe de secours.

### Inscription sous Bash / Bash enrollment

Dans la session du compte choisi, sans sudo, remplacer l’index droit si
nécessaire. Attendre `enroll-completed` puis vérifier `verify-match`.
Run as the selected user without sudo. Change the finger if needed.
Wait for `enroll-completed`, then confirm `verify-match`.

```bash
fprintd-list "$USER"
fprintd-enroll -f right-index-finger
fprintd-verify -f right-index-finger
fprintd-list "$USER"
```

### Installation and GNOME enrollment

On main, `--full`, `nixosModules.full` and
`nixosModules.default` select GEN 23 GNOME settings plus later GDM display and warmup changes, including T1Bridge,
local calibration import, sudo, Polkit and fingerprint unlock. Initial login
uses a password. Enrollment is optional and never performed by the installer.
Use the preparation command above from a clean checkout with the pinned
Linux 6.18.70 kernel. Mount the original Apple EFI at /mnt/boot with
combined.memboot and FDRData. Adjust the country and local NVRAM options.
The sole declared normal account is selected automatically. For multiple
accounts add `--gnome-touchid alice` with the actual account name. A valid
normal account is required. Remove legacy HID and SOCW settings on migration.
Use `nixosModules.base` for minimal installations. Each PAM option can be disabled.

Sign in with a password, open **Touch ID Manager** from Activities or run
`mbp143-touchid`. Select a finger, click **Enroll** and authorize with your
password. Touch and lift as prompted without pressing the power button.
Wait for **Enrollment complete**, then click **Verify**. **Refresh** lists
enrolled fingers. **Delete** removes the selected finger. Keep password access.
A fresh physical installation still needs validation.

## Touch Bar avant connexion / Touch Bar before sign-in

Sur GEN 23, le journal du compte local `gdm-greeter` indique que systemd
ignorait `t1-touchbar.service` faute d'appartenance au groupe `t1bridge`.
Le profil T1Bridge avec GNOME et GDM ajoute uniquement ce compte d'accueil
au groupe de rendu. Le contrôle de session graphique locale active reste
dans le service matériel. Les deux sockets biométriques restent réservés
à root. Le mot de passe reste requis à la première connexion.

Le même programme affiche la rangée normale dans GDM et dans la session.
Maintenir Fn pour afficher F1 à F12. Relâcher Fn pour retrouver la rangée
normale. Le rendu commence sous GDM, après le démarrage du système.
Il ne s'étend ni à l'EFI ni aux consoles texte. Avant un essai de changement
de console, prévoir un clavier externe pour pouvoir revenir à GNOME.

Le fournisseur audio ne signale la disponibilité du volume que lorsque
WirePlumber connaît la sortie par défaut. Les trois boutons restent visibles
dès le premier rendu et inactifs tant que cette sortie manque. La disponibilité
audio de GDM peut différer de celle de la session. Le bord gauche logiciel
d'Échap était déjà à zéro. Une marge droite de 24 pixels sur 2170 est testée
près de Touch ID. Le dessin et les zones tactiles partagent les mêmes
limites. Vérifier visuellement les marges, le dernier bouton, Fn, le passage
à la session et le retour à GDM après déconnexion. Pour désactiver le rendu
avant connexion, régler `hardware.macbookpro143.touchId.greeter = false;`.
Pour annuler aussi la disposition, reprendre la génération précédente.

GEN 23 logs showed the primary GDM greeter failed the renderer group check.
The GNOME T1Bridge profile adds only the local gdm-greeter account to the
renderer group. Active graphical seat checks and root-only biometric sockets
remain in place. The normal row is shared with the desktop. Hold Fn for
F1 through F12 and release to restore the normal row. This starts at GDM,
not during firmware boot or on text consoles. Have an external keyboard
available to switch back before attempting a VT change.

Volume icons are visible immediately. Taps require a usable default audio
sink, which may be unavailable in GDM. Escape already starts at pixel zero.
A trial 24-pixel right margin on the 2170-pixel panel applies to both drawing
and hit testing. Check both edges, Fn, sign-in and logout on hardware.
Disable the greeter option above to restore session-only rendering, or
boot the previous generation to revert the layout too.

## Premier appel après démarrage / First request after boot

Sur GEN 24, le premier démarrage du relais a échoué pendant la préparation
des trousseaux T1. systemd a attendu deux secondes avant de le relancer.
Sur deux démarrages, le délai mesuré entre le début de xART et la disponibilité
de fprintd était de 5,26 s environ. Ce délai ne mesure pas directement l’attente
devant sudo. Lors du démarrage suivant de fprintd dans la même session, le
contrôle de disponibilité du relais a pris 29 ms. La cause du premier échec
reste ouverte.

L’option expérimentale `hardware.macbookpro143.touchId.warmup = true;`
demande le démarrage de xART après la préparation locale prévue vers 25 s.
Elle exige le marqueur d’autorisation et un trousseau T1 existant non vide.
xART lance son relais habituel. Aucune inscription ou vérification n’est
demandée. Les règles PAM restent identiques. La préparation peut maintenir
ces services actifs plus tôt, y compris avant connexion. Pour revenir au
démarrage à la demande, fixer `warmup = false;` dans le profil complet puis reconstruire et redémarrer.

Pour comparer, chronométrer le premier `sudo -k -v` après redémarrage et
le second, sans lancer le gestionnaire ni verrouiller la session avant le
premier essai. Noter le temps depuis le démarrage. Contrôler le mot de passe
de secours. Fonctionnement après veille et consommation à vérifier.

Enabled by default in full when PAM is enabled, the setting above queues xART after local approval when an existing
nonempty T1 keybag is present. The normal relay starts with xART. This does
not request a scan or change PAM. Services may become active earlier, even
before sign-in. Two boots showed about 5.26 s from xART start to fprintd
readiness, including one relay failure and retry. This is not a measurement
of sudo latency. The first failure remains unexplained. Compare the first
and second sudo prompts after boot before using other fingerprint clients.
Check password fallback, sleep and idle power. Set `warmup = false;` and reboot
into a rebuilt system to restore on-demand activation.

## Legacy Touch Bar driver and T1Bridge compatibility

The GNOME Touch ID profile explicitly disables the legacy HID Touch Bar path:

\`\`\`nix
touchbar.enable = false;
touchbar.socwResume = false;
\`\`\`

This exclusion is intentional. The legacy apple_ibridge Touch Bar driver
and its SOCW suspend/resume hooks must not run alongside T1Bridge.

**This does not disable or abandon the physical Touch Bar.**

T1Bridge provides a separate implementation through its user-space
`t1-touchbar` service. Its operation must be qualified independently.

Required hardware validation:
- Touch Bar detection after boot.
- Display and interaction with the Touch Bar.
- Correct operation after suspend and resume.
- No conflict between T1Bridge and legacy HID drivers.

Do not re-enable the legacy Touch Bar path without dedicated compatibility tests.
