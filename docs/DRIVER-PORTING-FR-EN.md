# Correctifs audio CS8409 et Touch Bar T1 — guide de portage

[Compilation reproductible sans Nix, intégrité et désinstallation / Reproducible non-Nix build, integrity and removal](PORTABLE.md) · [Service SOCW / SOCW unit](SOCW-RESUME.md)
# CS8409 audio and T1 Touch Bar fixes — porting guide

Ce document décrit les correctifs au niveau des sources Linux, pas seulement leur intégration NixOS. Il s'adresse aux mainteneurs de distributions, empaqueteurs de noyaux et utilisateurs avancés qui souhaitent reproduire, auditer ou porter les changements sur une autre distribution.

This document describes Linux source-level fixes, not just their NixOS integration. It is intended for distribution maintainers, kernel packagers and advanced users who want to reproduce, audit or port the changes to another distribution.

---

## 1. Historique et périmètre / History and scope

### Français

Le MacBookPro14,3 (A1707, 2017, Intel Kaby Lake, Apple T1, codec Cirrus Logic CS8409) présente plusieurs problèmes distincts. Il ne faut pas les regrouper sous une cause unique sans preuve.

| Génération | Correction | État observé |
|---|---|---|
| Gen 7 | Audio CS8409 après perte de l'état du codec à la reprise | Haut-parleurs internes et microphone confirmés fonctionnels sur le Mac de référence après S3. Prise casque non qualifiée. |
| Gen 7 | Base T1/Touch Bar et diagnostic de reprise | La Touch Bar reste un problème distinct après certains cycles S3. |
| Gen 8 | Reprise T1/Touch Bar et séquence ACPI SOCW automatisée | Candidate opt-in ; validation physique complète et répétée encore requise. |
| Gen 8 | Conservation du correctif audio Gen 7 | Ne pas réintroduire une ancienne version du pilote ni remplacer la correction audio déjà validée. |

Gen 7 n'est donc pas « audio à faire » : elle a déjà corrigé le retour du son interne et du microphone. Gen 8 conserve cette base et traite le chemin T1/Touch Bar. Les correctifs audio, T1 HID, contrôleur Alpine Ridge et Wi-Fi sont des couches séparées ; une réussite dans l'une ne prouve pas la réussite des autres.

### English

The 2017 MacBookPro14,3 (A1707, Intel Kaby Lake, Apple T1, Cirrus Logic CS8409 codec) has several distinct issues. Do not assume a single root cause without evidence.

| Generation | Fix | Observed status |
|---|---|---|
| Gen 7 | CS8409 audio state recovery after resume | Internal speakers and microphone were confirmed working on the reference Mac after S3. Headphone output is not qualified. |
| Gen 7 | T1/Touch Bar baseline and resume diagnosis | Touch Bar remains a separate issue after some S3 cycles. |
| Gen 8 | T1/Touch Bar resume lifecycle and automated ACPI SOCW sequence | Opt-in candidate; full repeated hardware qualification is still required. |
| Gen 8 | Preserve Gen 7 audio fix | Do not regress to an older codec driver or replace the already validated audio recovery. |

Gen 7 is not an unfinished audio task: internal speakers and microphone recovery have already been demonstrated. Gen 8 preserves that baseline and addresses the T1/Touch Bar path. Audio, T1 HID, Alpine Ridge and Wi-Fi are separate layers; success in one does not prove success in another.

---

## 2. Symptômes et mécanismes / Symptoms and mechanisms

### CS8409 — audio

**Français.** Après une veille S3, le contrôleur PCI peut revenir en D0 et ALSA peut toujours détecter le codec, alors que le son reste absent. La restauration des registres HDA mis en cache ne garantit pas que le codec et les amplificateurs externes aient retrouvé la programmation appliquée au démarrage. Le correctif Gen 7 conserve un état de référence GPIO établi après la séquence de démarrage et détecte sa perte à la reprise système. Si le masque ou la direction GPIO a changé, il rejoue la séquence de configuration du codec, puis réinitialise les indicateurs d'initialisation des flux afin que les flux déjà ouverts puissent refaire leur configuration.

**English.** After S3, the PCI controller may return to D0 and ALSA may still detect the codec while audio remains silent. Restoring cached HDA registers does not guarantee that the codec and external amplifiers have recovered their boot-time configuration. The Gen 7 fix stores the GPIO mask and direction after boot setup and checks for state loss on system resume. If either value changed, it replays codec boot setup and resets stream initialization markers so streams that remained open can configure the codec again.

Le correctif ne prétend pas lire directement l'état électrique des amplificateurs. Les lectures GPIO à tous les bits à un sont traitées comme invalides. Le chemin de récupération est limité aux événements de reprise/restauration système ; le runtime PM ordinaire ne doit pas déclencher une nouvelle séquence de démarrage.

The fix does not claim to directly read amplifier electrical state. All-ones GPIO reads are treated as invalid. Recovery is restricted to system resume/restore events; ordinary runtime PM must not trigger another boot sequence.

### T1 / Touch Bar

**Français.** Le pilote T1 doit gérer une interface HID de mode qui peut être présente sans interface d'affichage. Les chemins de détection, retrait, suspension, reprise et reprise après réinitialisation doivent préserver la propriété des ressources (gestionnaire input, sysfs, références USB) indépendamment du simple indicateur « actif ». La correction T1 Gen 8 sépare la propriété de l'installation (setup_owned) de l'état actif, prend en compte les chemins resume et reset_resume, et évite de réutiliser un état d'affichage absent sur le T1. Elle conserve les exigences de deux interfaces des appareils T2.

**English.** The T1 driver must handle a mode HID interface that can exist without a display interface. Probe, remove, suspend, resume and reset-resume must preserve ownership of input-handler, sysfs and USB-reference resources independently of a simple active flag. The Gen 8 T1 change separates setup ownership (setup_owned) from active state, handles both resume and reset_resume, and avoids relying on a display state that does not exist on T1. T2 devices retain their two-interface requirements.

### SOCW — séquence firmware / firmware sequence

Le hook SOCW est une mesure distincte du correctif HID. Il appelle la méthode ACPI observée sur le MacBookPro14,3 : \_SB_.PCI0.XHC1.RHUB.ASOC.SOCW, avec 0x0 avant la suspension et 0x1 après la reprise. Il reste opt-in, limité au modèle exact et à Linux 6.18 dans la candidate actuelle. Il ne prouve pas à lui seul la reprise du Wi-Fi, de l'audio ou de tous les contrôleurs USB.

The SOCW hook is separate from the HID fix. It calls the ACPI method observed on the MacBookPro14,3: \_SB_.PCI0.XHC1.RHUB.ASOC.SOCW, with 0x0 before suspend and 0x1 after resume. It remains opt-in, restricted to the exact model and Linux 6.18 in the current candidate. It does not by itself prove Wi-Fi, audio or all USB controllers recover.

---

## 3. Sources de référence et provenance / Pinned source provenance

Ne jamais appliquer un patch à « la dernière version » sans relever la révision exacte. Le dépôt épingle actuellement les sources suivantes :

Never apply a patch to "the latest version" without recording the exact revision. The repository currently pins:

| Composant / Component | Dépôt amont / Upstream | Révision / Revision |
|---|---|---|
| Pilote Apple T1 / Apple T1 driver | [AJ-dev-i60/t1-touchbar](https://github.com/AJ-dev-i60/t1-touchbar) | 20d65c7b0fe6d05ea9734f869b27384a62de5109 |
| Pilote audio CS8409 / CS8409 audio driver | [davidjo/snd_hda_macbookpro](https://github.com/davidjo/snd_hda_macbookpro) | 1931615d723899f64b352e9e7ed2368c21c49728 |
| Noyau Linux de qualification matérielle / hardware-qualified kernel | [gregkh/linux](https://github.com/gregkh/linux) | v6.18.70 |
| Sources Linux additionnelles testées / additional tested kernel sources | [gregkh/linux](https://github.com/gregkh/linux) | v6.12.123, v7.3.10 ; [torvalds/linux](https://github.com/torvalds/linux) v7.4 |

Les versions 6.12, 6.18, 7.3 et 7.4 ont fait l'objet de vérifications d'application et de compilation CI pour les variantes déclarées. Cela ne signifie pas que chaque version a été testée physiquement. La qualification matérielle Gen 7 citée ici concerne Linux 6.18.70.

Patch application and CI compilation were checked for the declared 6.12, 6.18, 7.3 and 7.4 source series. This does not mean every version was physically tested. The Gen 7 hardware qualification referenced here used Linux 6.18.70.

---

## 4. Fichiers source à partager / Source files to share

| Fichier / File | Rôle / Purpose |
|---|---|
| packages/cs8409-resume.patch | Correctif source de reprise GPIO CS8409, issu de la base Gen 7 / Gen 7 CS8409 GPIO resume source patch |
| packages/cs8409.nix | Exemple de recette de préparation et compilation Kbuild, spécifique à Nix / Nix-specific Kbuild recipe example |
| packages/t1-resume.patch | Correctif source du cycle de vie HID T1 / T1 HID lifecycle source patch |
| packages/touchbar.nix | Exemple de recette Kbuild spécifique à Nix / Nix-specific Kbuild recipe |
| scripts/adapt-cs8409-patch.py | Adaptation contrôlée des contextes d'en-tête HDA pour les séries 7.x / Guarded HDA header context adaptation for 7.x |
| scripts/adapt-cs8409-jack.py | Vérification/adaptation du helper jack-table CS8409 / CS8409 jack-table helper check/adaptation |
| tests/cs8409-resume.c, tests/t1-lifecycle.c | Tests ciblés avec doublures, pas tests matériels / Focused stub-based tests, not hardware tests |
| docs/RESUME-AUDIT.md | Analyse des causes, références amont et limites / Root-cause analysis, upstream references and limitations |
| docs/S3-FIELD-TEST.md | Chronologie des essais S3 et observations matérielles / S3 test timeline and hardware observations |

La recette Nix n'est pas nécessaire pour porter le correctif. Les fichiers patch, les sources amont épinglées, les fichiers de test et les instructions Kbuild constituent la partie réutilisable. Les autres distributions peuvent traduire la recette dans leur système de paquets (RPM, DEB, PKGBUILD, ebuild, etc.) sans changer la logique du patch.

The Nix derivation is not required to port the fix. Patch files, pinned upstream sources, focused tests and Kbuild instructions are the reusable part. Other distributions can express the build in their own packaging system (RPM, DEB, PKGBUILD, ebuild, etc.) without changing patch semantics.

---

## 5. Procédure de portage indépendante de NixOS / NixOS-independent porting procedure

### Étape 1 — identifier le noyau réellement ciblé / Identify the exact target kernel

Sur la machine cible, relever la version et le paquet noyau. Ne pas supposer que uname -r suffit pour identifier les sources : relever aussi le commit/tag correspondant et la configuration de compilation.

On the target machine, record the running kernel and kernel package. Do not assume uname -r identifies the source tree: also record the matching commit/tag and build configuration.

~~~bash
uname -a
uname -r
test -e /lib/modules/$(uname -r)/build
readlink -f /lib/modules/$(uname -r)/build
grep -E 'CONFIG_(SND_HDA_CODEC_CS8409|HID|USB|ACPI)' \
  /boot/config-$(uname -r) 2>/dev/null || true
~~~

Installer les en-têtes et fichiers de développement correspondant exactement au noyau cible. Pour une compilation externe, le répertoire Kbuild doit correspondre au noyau qui chargera le module. Une compilation contre un autre noyau n'est pas une validation.

Install headers and development files matching the exact target kernel. For an external module build, the Kbuild directory must match the kernel that will load the module. Building against a different kernel is not validation.

### Étape 2 — récupérer les sources épinglées / Fetch the pinned source trees

~~~bash
git clone https://github.com/AJ-dev-i60/t1-touchbar.git t1-touchbar
git -C t1-touchbar checkout 20d65c7b0fe6d05ea9734f869b27384a62de5109

git clone https://github.com/davidjo/snd_hda_macbookpro.git snd_hda_macbookpro
git -C snd_hda_macbookpro checkout 1931615d723899f64b352e9e7ed2368c21c49728

git -C t1-touchbar rev-parse HEAD
git -C snd_hda_macbookpro rev-parse HEAD
~~~

Conserver les deux sorties rev-parse avec le rapport de build. Ne jamais modifier les sources de travail sans garder une copie propre de la révision amont.

Keep both rev-parse outputs with the build report. Never edit the working source tree without retaining a pristine copy of the upstream revision.

### Étape 3 — vérifier le patch avant toute modification / Check patches before changing source

Depuis une copie propre des sources, commencer par vérifier l'applicabilité stricte. Ne pas utiliser --fuzz, ne pas ignorer les rejets et ne pas supprimer des hunks pour obtenir artificiellement un résultat positif.

From a clean source copy, first check strict applicability. Do not use --fuzz, ignore rejects or delete hunks just to manufacture a successful result.

~~~bash
# Touch Bar / T1
cd t1-touchbar
git status --short
patch --dry-run --batch --forward --fuzz=0 -p1 \
  < ../nixos-macbookpro143/packages/t1-resume.patch

# CS8409 : appliquer les fichiers correspondant à la série noyau.
# Les chemins et l'ordre sont décrits dans packages/cs8409.nix.
~~~

Pour CS8409, le dépôt amont fournit plusieurs couches de sources et de Makefiles. La recette actuelle sélectionne le sous-arbre HDA selon la série noyau, copie les Makefiles et en-têtes Apple nécessaires, puis applique les diffs C/H. En 6.12, trois anciens patches sont appliqués avec patch --fuzz=0. En 6.18 et 7.x, les diffs modernes sont vérifiés avec git apply --check avant git apply. Les en-têtes 7.3/7.4 sont adaptés par script car les contextes upstream ont changé.

For CS8409, the upstream repository provides several source and Makefile layers. The current recipe selects the HDA subtree by kernel series, copies the required Makefiles and Apple headers, then applies C/H diffs. On 6.12, three legacy patches are applied with patch --fuzz=0. On 6.18 and 7.x, modern diffs are checked with git apply --check before git apply. The 7.3/7.4 headers are adapted by a script because upstream context changed.

### Étape 4 — adapter les sources, pas le sens du correctif / Adapt source context, not patch semantics

Si un patch ne s'applique plus :

1. Identifier chaque hunk rejeté et le fichier amont exact.
2. Comparer le code autour de la fonction ciblée entre la révision de référence et la nouvelle révision.
3. Vérifier si l'API ou le comportement a changé (types, membres, callback PM, ownership, ordre d'initialisation).
4. Réécrire le patch sur le nouveau code en préservant l'intention et les invariants.
5. Examiner le diff complet ; vérifier qu'aucun champ, include, chemin d'erreur ou garde de compatibilité n'a été perdu.
6. Ajouter un test ou une assertion ciblant le changement de structure/API.
7. Refaire l'application stricte sans fuzz depuis une copie propre.

When a patch no longer applies:

1. Identify every rejected hunk and the exact upstream file.
2. Compare the code around the target function between the reference and new revisions.
3. Check whether the API or behavior changed (types, members, PM callback, ownership, initialization order).
4. Rewrite the patch against the new code while preserving intent and invariants.
5. Review the full diff; ensure no field, include, path, error handling or compatibility guard was lost.
6. Add a test or assertion for the changed structure/API.
7. Re-run strict application without fuzz from a clean source copy.

**Exemple CS8409 / CS8409 example.** L'API jack-table a évolué d'un tableau vers une liste sur les séries 7.x. Il ne suffit pas de déplacer les lignes du patch : il faut vérifier le type déclaré, la structure d'initialisation et le helper consommateur. Le script d'adaptation actuel reconnaît les contextes attendus et échoue si le code ne correspond pas. Ce comportement fail-closed est volontaire : une nouvelle API exige une adaptation revue, pas une substitution automatique.

The CS8409 jack-table API changed from an array to a list in 7.x. Moving patch lines is not enough: inspect the declared type, initializer and consuming helper. The current adapter recognizes expected contexts and fails if the source differs. This fail-closed behavior is intentional: a new API requires a reviewed adaptation, not blind text substitution.

### Étape 5 — construire avec Kbuild / Build with Kbuild

La compilation doit utiliser les sources et en-têtes du noyau cible et ses options de module. Exemple générique pour un pilote externe dont le Makefile est déjà adapté :

Build against the target kernel sources and module configuration. Generic example for an external driver whose Makefile is already adapted:

~~~bash
KVER="$(uname -r)"
KDIR="/lib/modules/$KVER/build"

test -e "$KDIR/Makefile"
make -C "$KDIR" M="$PWD" modules
modinfo ./*.ko
modinfo -F vermagic ./*.ko
~~~

Pour CS8409, la recette du dépôt construit le module depuis le sous-arbre HDA correspondant, avec les Makefiles du dépôt amont et les options de compilation Apple requises. Ne pas supposer qu'un simple make à la racine du dépôt amont suffit.

For CS8409, this repository's recipe builds from the matching HDA subtree, using the upstream Makefiles and required Apple compile flags. Do not assume a simple make from the upstream repository root is sufficient.

Le vermagic doit correspondre au noyau cible. Le succès de Kbuild ne prouve ni le chargement, ni le son, ni la reprise S3.

The vermagic must match the target kernel. A successful Kbuild does not prove module loading, audio output or S3 recovery.

### Étape 6 — tester progressivement / Test incrementally

- Tests unitaires ciblés des transitions et chemins d'erreur.
- Compilation du module pour chaque noyau annoncé.
- Vérification du module réellement sélectionné/chargé et de son vermagic.
- Test audio séparé : haut-parleurs internes, microphone, casque, volume/mute et reprise S3.
- Test T1 séparé : OLED, tactile, touches Fn, input devices, journal du pilote et reprise S3.
- Test Wi-Fi, Thunderbolt et trackpad séparément.
- Conserver une génération/noyau de retour arrière et ne pas tester sur la seule installation utilisable.

- Focused tests for transitions and error paths.
- Build the module for every claimed kernel.
- Verify the module actually selected/loaded and its vermagic.
- Separate audio test: internal speakers, microphone, headphones, volume/mute and S3 resume.
- Separate T1 test: OLED, touch, Fn keys, input devices, driver journal and S3 resume.
- Test Wi-Fi, Thunderbolt and trackpad separately.
- Keep a rollback kernel/generation and never experiment on the only usable installation.

---

## 6. Résultats connus et limites / Known results and limits

| Domaine / Area | Résultat / Result |
|---|---|
| CS8409 Gen 7 | Haut-parleurs internes et microphone fonctionnels après S3 sur la machine de référence ; casque non qualifié. / Internal speakers and microphone work after S3 on reference hardware; headphones unqualified. |
| CS8409 build | Application stricte et compilation CI sur les séries déclarées. / Strict patch application and CI builds on declared series. |
| T1 lifecycle | Tests C ciblés avec doublures ; ils ne prouvent pas la concurrence noyau ni le comportement physique. / Focused C tests with stubs; they do not prove kernel concurrency or physical behavior. |
| SOCW | Méthode ACPI observée manuellement sur MacBookPro14,3 ; hook automatisé Gen 8 encore candidat. / ACPI method manually observed on MacBookPro14,3; automated Gen 8 hook remains a candidate. |
| S3 global | Non qualifié sur toutes les combinaisons de matériel, firmware et noyau. / Not qualified across all hardware, firmware and kernel combinations. |

Une correction locale ne doit pas être présentée comme une correction upstream Linux. Les patches de ce dépôt sont des adaptations de sources tierces épinglées. Avant toute soumission upstream, séparer les changements minimaux par sous-système, supprimer les détails propres à NixOS, ajouter les références de matériel et les traces expurgées, puis suivre le processus de contribution du mainteneur concerné.

A local fix must not be presented as an upstream Linux fix. These patches adapt pinned third-party sources. Before submitting upstream, split minimal changes by subsystem, remove NixOS-specific details, add hardware references and sanitized logs, then follow the relevant maintainer's contribution process.

---

## 7. Reproductibilité et rapport à fournir / Reproducibility and report template

Pour chaque nouvelle distribution ou version noyau, publier un rapport sans données privées avec :

For every new distribution or kernel version, publish a report without private data containing:

~~~text
Machine model:
Distribution and release:
Kernel package/version:
Kernel source commit/tag:
Kernel config relevant options:
T1 source commit:
CS8409 source commit:
Patch revision/hash:
Patch check command and result:
Adapter changes (if any):
Kbuild command and result:
Module vermagic:
Loaded module path:
Boot test:
S3 test:
Audio: speakers / microphone / headphones:
Touch Bar: OLED / touch / Fn:
Wi-Fi / Thunderbolt / trackpad:
Known failures and full sanitized logs:
~~~

Ne jamais publier numéro de série, adresse MAC, NVRAM Wi-Fi, firmware Apple, clés, identifiants ou journaux bruts contenant des informations personnelles.

Never publish serial numbers, MAC addresses, Wi-Fi NVRAM, Apple firmware, keys, credentials or raw logs containing personal information.

---

## 8. Références du dépôt / Repository references

- [README français](../README.md) · [English README](../README.en.md)
- [Audit reprise audio/T1](RESUME-AUDIT.md)
- [Essais S3](S3-FIELD-TEST.md)
- [État des validations](STATUS.md)
- [CI GitHub](https://github.com/emaxcs/nixos-macbookpro143/actions)
- [Pull Request Gen 8](https://github.com/emaxcs/nixos-macbookpro143/pull/2)
