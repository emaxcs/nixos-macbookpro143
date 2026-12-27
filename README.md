# NixOS MacBookPro14,3 — qualification GEN 8

**[État de chaque périphérique](docs/HARDWARE.md)** · [GEN 7 → GEN 8](docs/GEN8.md) · [Kbuild Linux](docs/PORTABLE.md) · [Tests](docs/STATUS.md) · [Changelog](CHANGELOG.md)

GEN 7 est le témoin local. GEN 8 désigne la candidate de qualification, indépendamment du numéro de génération NixOS et de la version Git. Le ZIP alpha.1 ne contient pas ces changements. Le mode --full laisse SOCW et SXFP désactivés. En cas de régression, sélectionner GEN 7 au démarrage et conserver la configuration précédente.

[English documentation](README.en.md)

**Installation :** [guide pas à pas FR](docs/OFFLINE.md) · [EN step-by-step](docs/OFFLINE.en.md) · [Télécharger le ZIP Wi-Fi](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.1.0-alpha.1/mbp143-offline-wifi.zip) · [SHA256SUMS](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.1.0-alpha.1/SHA256SUMS) · [Versions](https://github.com/emaxcs/nixos-macbookpro143/releases).

**Objectif :** le Wi-Fi est le prérequis réseau ; `--full` prépare l'ensemble du profil matériel candidat, pendant l'installation officielle manuelle ou après le premier démarrage de l'installation graphique. Voir les guides pour les commandes, les protections et les tests physiques.

Module matériel expérimental pour le MacBook Pro 15 pouces A1707 (2017, Intel Kaby Lake + Radeon, Apple T1). La construction seule préserve l’EFI. L’installation et le mode --boot peuvent écrire sur l’ESP. Aucun DKMS ni téléchargement de pilotes à chaque démarrage. Le bootstrap explicite requiert root pour préparer la configuration officielle.

**Statut : prototype matériel en cours de qualification.** Gen 7 a déjà corrigé la reprise audio CS8409 : haut-parleurs internes et microphone confirmés fonctionnels après S3 sur la machine de référence (casque non qualifié). Gen 8 conserve cette correction et travaille sur la reprise T1 / Touch Bar avec une séquence ACPI SOCW automatisée, encore candidate. Les compilations CI ne remplacent pas les essais physiques. Les fonctions expérimentales restent désactivées par défaut. Ne pas effacer macOS pour ce prototype.

## Noyaux ciblés au 26 décembre 2026

Le pin nixpkgs correspond à la branche stable NixOS 26.11 au moment de l'audit.

| Noyau | Rôle | Application patches audio | Compilation | Activable par module |
|---|---|---|---|---|
| 6.18.70 | NixOS 26.11 par défaut, LTS | OK | OK en local | opt-in |
| 6.12.123 | LTS précédent | OK | OK en local | opt-in |
| 7.3.10 | série non-LTS | OK après adaptation de contexte | OK en local | non |
| 7.4 | linuxPackages_latest | OK après adaptation de contexte | OK en local | non |

Les tests d'application sont stricts, sans fuzz. L'adaptation 7.x préserve les nouveaux champs et l'include de composants HDA. La compilation est distincte du comportement matériel ; aucun test sur le Mac physique n'est sous-entendu.

## 1. Installation officielle NixOS (parcours principal)

**Sans Ethernet : utiliser d'abord le [kit USB Wi-Fi hors ligne](docs/OFFLINE.md).**
Il est conçu pour la session live officielle et le premier démarrage, avant
toute récupération Git. Le ZIP est publié en release par GitHub Actions et ne requiert
ni Nix ni réseau pour exécuter le sauvetage. Il n'est pas une installation
NixOS complète hors ligne.

Le flake distant utilise l'archive GitHub versionnée : Nix enregistre son
empreinte NAR dans le lock. Le fetcher `github:` de Nix 2.35.6 ne sait
pas lire les identifiants Git SHA-256 de ce dépôt ; l'entrée tarball évite
cette dépendance au format des objets Git. En version stable, utiliser
l'archive d'un tag qualifié plutôt que la branche main.


**Ces commandes sont des candidates de développement, pas encore une procédure de production.**
Télécharger l'ISO x86_64 officielle depuis https://nixos.org/download/ et utiliser
l'installateur habituel. Le profil ne remplace ni le bureau choisi ni le stockage.
Prévoir un clavier USB et un accès réseau alternatif (Ethernet USB-C ou partage USB)
si le Wi-Fi ne fonctionne pas sur l'ISO.

Avant de modifier le disque : sauvegarder macOS et l'ESP Apple **hors machine**.
Vérifier la présence de `EFI/APPLE/EMBEDDEDOS/combined.memboot`. Préserver le
firmware T1, l'ESP et idéalement macOS pour la récupération. Le projet ne
partitionne, ne formate et ne monte aucun disque automatiquement.

### Après le premier démarrage

Sur un MacBookPro14,3 uniquement, avec une configuration NixOS officielle
non-flake dans /etc/nixos :

```bash
sudo nix --extra-experimental-features 'nix-command flakes' run \
  tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap
```

Cette commande détecte le modèle, prépare flake.nix et mbp143.nix, résout
flake.lock sans écraser un fichier existant différent. Elle conserve
configuration.nix et hardware-configuration.nix. Elle n'active rien.

Une fois la CI et le matériel qualifiés, l'option `-- --boot` construit
puis prépare la nouvelle génération pour le prochain démarrage.
Le mode `-- --candidate --boot` active en plus les pilotes audio et Touch Bar,
et le contournement NVMe ; il exige que le firmware Apple soit présent sur
l'ESP montée. Ne pas utiliser ce mode avant qualification. Le mode
`--candidate` est à sélectionner dès la première préparation ; pour une
configuration déjà créée, modifier mbp143.nix explicitement.

### Pendant l'installation officielle en mode manuel

Après avoir préparé et monté les partitions de test et préservé l'ESP :

```bash
sudo nixos-generate-config --root /mnt
# Personnaliser /mnt/etc/nixos/configuration.nix (utilisateur, bureau, bootloader...)
sudo nix --extra-experimental-features 'nix-command flakes' run \
  tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap -- --root /mnt
```

Après vérification, lancer l'installation officielle :
```bash
sudo nixos-install --flake path:/mnt/etc/nixos#macbookpro143
```

Le raccourci `-- --root /mnt --install` prépare la configuration et lance
nixos-install explicitement. Il ne crée ni partitions, ni partitions de
démarrage, ni comptes utilisateur. Le programme nixos-install standard écrit
sur le système de fichiers cible et son bootloader selon la configuration locale.

### Intégration dans un flake existant

Le script refuse les configurations Git ou les fichiers flake existants
différents : intégrer manuellement `mbp143.nixosModules.default`, avec
`nixpkgs.follows = "mbp143/nixpkgs"` et
`hardware.macbookpro143.enable = true`. Le template
`templates/official-install` illustre le flake d'hôte complet.

### Construction et retour arrière

```bash
sudo nixos-rebuild build --flake path:/etc/nixos#macbookpro143
sudo nixos-rebuild boot --flake path:/etc/nixos#macbookpro143
```

Après redémarrage, utiliser `mbp143-health`, puis les tests dans
docs/VALIDATION.md. Si la génération ne démarre pas, sélectionner la
précédente dans le bootloader. Le store Nix est immuable et les générations
sont reproductibles à lock identique ; les données personnelles et le firmware
ne sont pas restaurés par le rollback.

## 2. Développement et qualification

```bash
export NIX_CONFIG='experimental-features = nix-command flakes'
nix flake lock path:.
nix flake check path:. --no-update-lock-file --print-build-logs
nix build --no-update-lock-file --no-link path:.#touchbar-lts612 path:.#cs8409-lts612
nix build --no-update-lock-file --no-link path:.#touchbar-stable73 path:.#cs8409-stable73
nix build --no-update-lock-file --no-link path:.#touchbar-latest path:.#cs8409-latest
```

Le lock est généré par Nix (CI GitHub) et commité. Nix vérifie les empreintes. Les pilotes
expérimentaux ne sont activables que sur les deux séries LTS ciblées.
Une compilation échouée bloque la promotion.

## 3. Mises à jour

La CI `Stable dependency candidate` teste automatiquement chaque semaine
la tête de la branche stable NixOS 26.11 et produit un patch de mise à jour
à examiner. Elle ne modifie pas main et ne déploie rien. Le passage à une
nouvelle version majeure de NixOS exige une révision du module et de la
branche surveillée.


1. Créer branche d'upgrade. Sélectionner une révision nixpkgs stable corrigée ; modifier le pin.
2. Relancer `nix flake lock`, examiner le diff, commiter le lock.
3. Vérifier les tests GitHub Actions et la résolution des modules sur les quatre noyaux.
4. Essai physique depuis une nouvelle génération boot ; conserver la dernière connue fonctionnelle.
5. Seulement après qualification : fusionner/taguer le résultat et déployer. Ne pas activer les mises à niveau automatiques sans cette procédure.
6. Si un noyau corrige une faille mais casse le pilote, arbitrer rapidement : utiliser un noyau sécurisé avec la fonction défaillante désactivée plutôt que geler indéfiniment les mises à jour.

Ne pas publier d'artefact personnel incluant NVRAM ou EFI ; la NVRAM locale, si intégrée, entre dans le store lisible localement. Les générations NixOS n'annulent pas un effacement d'ESP, un changement de firmware matériel, ni les modifications des données utilisateur.

Voir [le guide de portage source FR/EN](docs/DRIVER-PORTING-FR-EN.md), [l'audit de reprise audio/T1](docs/RESUME-AUDIT.md), [les essais S3](docs/S3-FIELD-TEST.md), docs/AUDIT.md, docs/VALIDATION.md et docs/STATUS.md.

## GitHub Actions et ISO live facultative

Le dépôt GitHub contient le workflow .github/workflows/ci.yml. Le lock généré par le runner GitHub est commité. Les builds suivants utilisent le lock. La CI est exécutée sur Ubuntu 24.04 x86_64 avec Nix installé par une action épinglée.

Après CI stable réussie, lancer manuellement le workflow « MacBookPro14,3 CI » (workflow_dispatch) pour générer deux ISO GNOME : baseline (pilotes expérimentaux désactivés) et candidate (Touch Bar/audio activés). Les ISO ne partitionnent pas automatiquement ni n'écrivent le firmware Apple. Ne jamais utiliser un effacement intégral des disques dans l'installateur graphique. Ne pas considérer l'ISO candidate comme stable avant tests physiques.

[Guide de portage audio CS8409 et Touch Bar T1, indépendant de NixOS (FR/EN)](docs/DRIVER-PORTING-FR-EN.md) · [Analyse des correctifs et limites](docs/RESUME-AUDIT.md#correctifs-candidats--candidate-fixes)

[Diagnostic S3 et candidate Thunderbolt Alpine Ridge](docs/S3-FIELD-TEST.md) — veille non qualifiée.
