# MacBookPro14,3 sous Linux et NixOS · MacBook Pro 15 pouces 2017

[English](README.en.md) · [Installation](docs/OFFLINE.md) · [Pilotes Linux](docs/PORTABLE.md) · [Tests matériels](docs/HARDWARE.md) · [CI](https://github.com/emaxcs/nixos-macbookpro143/actions)

Ce dépôt fournit un profil NixOS pour le **MacBookPro14,3 Intel A1707 avec puce T1**, un kit Wi-Fi pour l’installateur officiel et les correctifs à recompiler avec Kbuild. Vérifier le modèle dans macOS avec `sysctl -n hw.model`. Le modèle 13 pouces et les machines T2 ne sont pas couverts.

**Profil complet sur main · NixOS 26.11, Linux 6.18.70.** GNOME, GDM, Touch Bar via T1Bridge et Touch ID expérimental pour sudo, Polkit et le déverrouillage. La première connexion exige le mot de passe. [Inscription volontaire sous GNOME ou Bash](docs/TOUCH-ID.md#gnome-touch-id). Choisir `nixosModules.base` pour une intégration manuelle sans biométrie.

## Installer depuis main

Conserver les fichiers Apple originaux `combined.memboot` et `FDRData` dans `/boot/EFI/APPLE/EMBEDDEDOS`. Ne pas les partager. Créer un compte normal avec mot de passe. Avec plusieurs comptes, remplacer `--full` par `--gnome-touchid UTILISATEUR`. Les téléchargements 0.2.1 ci-dessous servent au secours Wi-Fi. Le bootstrap copie les sources localement et verrouille les dépendances. Pour reproduire une installation, remplacer `refs/heads/main` par le même identifiant de commit.

1. Sauvegarder macOS, les données et l’EFI. Garder le fichier Apple `EFI/APPLE/EMBEDDEDOS/combined.memboot`. Préférer un disque externe pour un premier essai.
2. Sur macOS, suivre le [guide USB](docs/OFFLINE.md). Télécharger le [script macOS](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/prepare-macos.sh) et les [sommes SHA-256](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/SHA256SUMS), ou le [ZIP de secours](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/mbp143-offline-wifi.zip). Conserver la calibration de la carte en privé.
3. Démarrer [NixOS x86_64 officiel](https://nixos.org/download/). Si nécessaire, depuis le kit extrait, exécuter `sudo bash wifi-rescue.sh --country FR` en remplaçant FR par le pays réel. Le secours recharge le pilote Wi-Fi et interrompt la connexion. Il ne rend pas toute l’installation hors ligne.
4. Sur une installation NixOS classique sans flake, préparer le profil complet avec la commande ci-dessous. Elle préserve la configuration locale. Pour une installation depuis la session live sur une cible déjà montée, suivre la [procédure /mnt](docs/OFFLINE.md).

```bash
sudo nix --extra-experimental-features 'nix-command flakes' run \
  'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap' \
  -- --full --country FR
```

**France uniquement, essai VHT80 facultatif.** Ajouter `--nvram /chemin/prive/wifi-nvram.txt --fr-regrev 258` à la commande ci-dessus. Par défaut, la calibration est reprise telle quelle. Seule la révision 258 a été essayée au redémarrage. [Autres profils, résultats et retour arrière](docs/BCM43602-VHT80.md#gen31).

Ajouter `--nvram /chemin/prive/wifi-nvram.txt` si nécessaire. Relire les fichiers générés, vérifier l’espace EFI et conserver la génération fonctionnelle. Ensuite seulement, construire et préparer le prochain démarrage.

```bash
sudo nixos-rebuild build --flake path:/etc/nixos#macbookpro143
sudo nixos-rebuild boot --flake path:/etc/nixos#macbookpro143
```

Pour un flake existant, importer `mbp143.nixosModules.full` une seule fois avec le noyau épinglé. Le profil de base reste disponible pour une intégration manuelle. `--wifi` conserve le pilote standard et prépare uniquement le contournement réseau. Le profil complet emploie des modules externes non signés. Ne pas désactiver les protections pour les charger.

Après connexion, ouvrir **Gestion de Touch ID** dans les applications GNOME ou lancer `mbp143-touchid`. Choisir un doigt pour l’inscrire, suivre la progression, puis tester la reconnaissance et le refus. Le gestionnaire permet aussi de supprimer une empreinte et de consulter les services PAM.

## Ce qui a changé

| Symptôme | Intervention et preuve |
|---|---|
| Broadcom BCM43602, perte du 5 GHz après S3 | Réponses aux transitions BSS et restauration du contrôle du frontal radio Apple avant le chargement du firmware. [Correctif FEM Linux](docs/BCM43602-FEM.md) à requalifier. Avec le précédent pilote, trois reprises courtes à 5 GHz et une à 2,4 GHz réussies sur Linux 6.18.70. [Mesures](docs/S3-FIELD-TEST.md) |
| BCM43602 à 40 MHz en FR/0 | [GEN 30, essais en connexion](docs/BCM43602-VHT80.md#live) sur le canal 100. Cinq révisions expérimentales ont établi une liaison à 80 MHz. Retour à FR/0 vérifié. Puissance, comportement radar et stabilité à confirmer avant déploiement. |
| Perte de son après veille | Le pilote Cirrus CS8409 surveille la perte d’état GPIO et réinitialise le chemin audio concerné. Haut-parleurs et micro testés, casque et très bas volume à requalifier. [Analyse](docs/RESUME-AUDIT.md) |
| Touch Bar indisponible après reprise | Gestion des références HID, reprise USB et séquence ACPI SOCW encadrée. Ne jamais détacher puis rattacher iBridge à chaud. [Touch ID expérimental du profil complet](docs/TOUCH-ID.md). [Détails](docs/SOCW-RESUME.md) |
| Erreurs PCIe Alpine Ridge | Séquencement SXFP ciblé. Les transferts Thunderbolt externes restent à tester. [Matrice](docs/HARDWARE.md) |

**Limites.** Les veilles observées ont duré environ 3 à 4 secondes. Le réveil automatique prématuré, les veilles longues, l’autonomie et une installation neuve de bout en bout restent à vérifier. Les numéros GEN dans les journaux sont des générations locales, indépendantes de la version publiée.

## Maintenir et revenir en arrière

- [Compiler sur Linux sans Nix](docs/PORTABLE.md) · [Correctifs et architecture](docs/DRIVER-PORTING-FR-EN.md) · [Sources Kbuild 0.2.1](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/mbp143-sources.tar.gz)
- [Compatibilité des noyaux](docs/STATUS.md) · [Journal des changements](CHANGELOG.md) · [Audit](docs/AUDIT.md)
- [Diagnostic et retour arrière](docs/VALIDATION.md). En cas de régression, sélectionner la génération précédente au démarrage puis restaurer la configuration et son verrou. Ne pas supprimer la génération de secours.

Code original sous MIT sauf exceptions, dont le gestionnaire Touch ID sous GPL-2.0-or-later. Pilotes et correctifs sous GPLv2 ou ISC selon les fichiers. Le ZIP ne contient aucun firmware. Téléchargement local facultatif avec `--firmware`. [Licences](LICENSES.md)

[Choix du chargeur au prochain démarrage (Apple EFI et OpenCore)](docs/BOOT-NEXT.md)
