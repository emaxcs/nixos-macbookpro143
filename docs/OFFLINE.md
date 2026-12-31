# Installation officielle NixOS — MacBookPro14,3 (2017, 15 pouces)

Utiliser main pour le profil complet. Le kit de secours 0.2.1 sert uniquement à rétablir le réseau. Lire les [prérequis Apple et comptes](../README.md) et la [procédure d’inscription](TOUCH-ID.md#gnome-touch-id).

Utiliser l’installateur officiel et conserver le projet local avec le verrou de l’hôte. Le profil complet inclut SOCW, SXFP et BCM43602 BTM/FEM.

[English](https://github.com/emaxcs/nixos-macbookpro143/blob/main/docs/OFFLINE.en.md)

Aucun firmware dans le ZIP. Pour la calibration privée avec le firmware système, utiliser `bash prepare-macos.sh --source /chemin/carte.txt`, puis `--nvram wifi-nvram.txt` sous Linux. Pour ajouter le firmware propriétaire de secours, placer `--firmware` en premier sur macOS puis utiliser `--firmware` sous Linux. Le script télécharge le binaire et son contrat depuis linux-firmware (20250627), contrôle leurs SHA-256 et les garde sur la clé privée. Lire la licence avant utilisation.

**Quatre reprises Wi-Fi courtes réussies sur la machine de référence. Une installation neuve reste à qualifier.**
Le parcours recommandé restaure le Wi-Fi depuis la session live officielle,
car l'installation standard peut nécessiter le réseau avant le premier boot.
Il ne s'agit pas d'une ISO modifiée ou d'une fermeture complète du store Nix.

## 1. Préparation depuis macOS

**Préparation automatique sur macOS.** Télécharger [prepare-macos.sh](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/prepare-macos.sh) et SHA256SUMS dans un dossier vide. Lire le script, le vérifier, puis le lancer sans sudo. Il télécharge et vérifie le kit. Ajouter `--source /chemin/prive/carte.txt` uniquement pour une calibration locale adaptée. Copier le dossier mbp143 sur la clé de données. Si cette étape réussit, ignorer l’extraction manuelle.

```bash
grep '  prepare-macos.sh$' SHA256SUMS | shasum -a 256 -c - && bash prepare-macos.sh
```

- [ISO graphique NixOS officielle x86_64](https://nixos.org/download/).
- [Télécharger directement le ZIP Wi-Fi](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/mbp143-offline-wifi.zip).
- [Télécharger SHA256SUMS](https://github.com/emaxcs/nixos-macbookpro143/releases/download/v0.2.1/SHA256SUMS).
- [Toutes les versions](https://github.com/emaxcs/nixos-macbookpro143/releases).

Le profil cible NixOS 26.11 verrouillé, noyau 6.18 LTS. Télécharger le ZIP et le fichier de contrôle dans le même dossier puis vérifier sur macOS :

```bash
cd ~/Downloads
grep '  mbp143-offline-wifi.zip$' SHA256SUMS | shasum -a 256 -c -
unzip mbp143-offline-wifi.zip -d mbp143
```

Continuer uniquement si le contrôle indique OK. Copier le dossier mbp143 sur la clé de données. Le [manuel officiel](https://nixos.org/manual/nixos/stable/) explique la création du support bootable. Tester de préférence sur disque externe.

1. Préparer l'USB d'installation et placer le contenu extrait du ZIP sur un
   support USB de données. Deux clés sont plus simples, ou une seule clé
   préparée avec une partition de données distincte lisible après démarrage.
   Ne pas copier le ZIP sur une partition avant d'y flasher une ISO : le
   flash efface les données. Un lecteur USB-C adapté suffit, pas de dock Ethernet.
2. Sauvegarder macOS, l'EFI et les données personnelles. Le kit ne touche pas
   à l'EFI ni au disque interne. Préserver le fichier Apple `EFI/APPLE/EMBEDDEDOS/combined.memboot` et une possibilité de récupération. Prévoir un clavier USB.
3. Préparer le NVRAM privé avant de quitter macOS. Le script fourni détecte
   automatiquement l'adresse MAC matérielle de la carte Wi-Fi sur ce modèle.
   Si tu disposes d'un fichier de calibration de ta propre carte :

   ```bash
   bash prepare-nvram.sh --source /chemin/prive/source.txt \
     --output wifi-nvram.txt
   ```

   Sinon, le candidat communautaire documenté par nohzafk peut être récupéré
   **explicitement** depuis macOS tant que le réseau est disponible :

   ```bash
   bash prepare-nvram.sh --reference --output wifi-nvram.txt
   ```

   Cette option télécharge uniquement sur ta machine et vérifie l'empreinte
   SHA-256 du fichier figé. Son origine est un dump communautaire BCM43602,
   et non une calibration certifiée de ton exemplaire. L'auteur indique
   `boardtype=0x61b`, `boardrev=0x1421` et trois antennes. Le script remplace
   uniquement macaddr ; il ne modifie ni puissance, ni antennes, ni regrev,
   ni ccode. La licence de redistribution du dump n'est pas établie, donc
   il n'est pas inclus dans le ZIP public. Si la détection macOS n'est pas
   possible, passer `--mac ADRESSE_MATERIELLE` avec la vraie adresse, jamais
   une adresse générique ou aléatoire. Garder la sortie privée sur la clé.

## 2. Dans la session live officielle

Maintenir Option/Alt au démarrage, sélectionner EFI Boot de la clé officielle et ouvrir la session graphique. Ouvrir la clé de données dans le gestionnaire de fichiers.

Ouvrir un terminal dans le dossier extrait (sur le support USB) :

```bash
cat /sys/class/dmi/id/product_name
sha256sum -c SHA256SUMS
sudo bash wifi-rescue.sh --country FR
```

Connecter au réseau avec le menu Wi-Fi du bureau.
Le script est limité au modèle exact et à l'adaptateur PCI 14e4:43ba.
Il ne demande pas le mot de passe, ne le stocke pas et n'envoie rien.
Il ne désactive pas le chiffrement WPA : seul le calcul de l'authentification
est confié au logiciel hôte plutôt qu'au microprogramme Broadcom.

Si le firmware standard ne charge pas, utiliser la copie privée préparée avec `--firmware` :

```bash
sudo bash wifi-rescue.sh --firmware --country FR
```

Si le problème persiste et qu'un NVRAM **correspondant à la carte** est disponible :

```bash
sudo bash wifi-rescue.sh --country FR --nvram ./wifi-nvram.txt
```

France : FR. Pour un autre pays, choisir son code ISO réel. Le kit ne fournit pas de fichier NVRAM universel : des fichiers communautaires
pour ce modèle ont des identifiants de carte et des réglages radio différents.
Ne pas substituer des valeurs de puissance, de pays, d'antennes ou de calibration.
Le contournement du firmware WPA vise notamment le blocage de l'authentification
même lorsque le réseau est visible ; il ne valide pas 2,4/5 GHz.

Tester la connexion effective avec le navigateur avant de lancer l'installateur.
Si aucune solution ne fonctionne, arrêter l'installation ; conserver macOS.
Un partage de connexion USB via téléphone peut être une alternative, sans dock.

## 3. Choisir UN parcours d'intégration du profil complet

### A. Recommandé : installateur graphique officiel, puis premier démarrage

Une fois Internet fonctionnel, utiliser l'installateur officiel habituel, de préférence sur disque externe de test. Conserver l'ESP et le firmware Apple. Redémarrer dans NixOS installé, réinsérer la clé de données, répéter l'étape 2 si nécessaire puis connecter Internet.

Dans un terminal ouvert dans le dossier USB, sur la configuration officielle non-flake :

```bash
NVRAM="$(realpath ./wifi-nvram.txt)"
sudo nix --extra-experimental-features 'nix-command flakes' run \
  'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap' \
  -- --full --country FR --nvram "$NVRAM" --boot
```

Si le fichier de calibration est inutile, supprimer la première ligne et l'option `--nvram "$NVRAM"`. Le bootstrap vérifie le modèle exact et la présence du firmware T1 sur l'ESP montée, conserve la configuration officielle (stockage, bureau, utilisateur), génère le flake et son lock, construit le profil complet et prépare la génération suivante. Il ne partitionne rien. Il s'arrête si un flake ou un fichier incompatible existe déjà. Redémarrer seulement si la construction réussit.


#### Conserver le NVRAM sur le système installé

Après le premier démarrage, ouvrir la clé USB dans le gestionnaire de fichiers. Identifier son montage et retrouver le fichier :

```bash
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS
sudo find /run/media /media /mnt -type f -name 'wifi-nvram.txt' 2>/dev/null
```

Remplacer le chemin source ci-dessous par celui trouvé. Ne pas écraser un fichier existant différent sans vérification :

```bash
sudo install -m 600 '/run/media/UTILISATEUR/CLE/wifi-nvram.txt' /etc/nixos/mbp143-wifi.nvram
sudo ls -l /etc/nixos/mbp143-wifi.nvram
```

Dans la commande bootstrap ci-dessus, remplacer l'affectation NVRAM par `NVRAM=/etc/nixos/mbp143-wifi.nvram`. Le bootstrap accepte un fichier destination identique et déclare `wifi.nvramFile = ./mbp143-wifi.nvram;`. La copie seule ne suffit pas : construire la génération et redémarrer. Pendant l'installation manuelle, la destination permanente est `/mnt/etc/nixos/mbp143-wifi.nvram` (après génération de la configuration). Ne jamais publier ce fichier personnel. Le bootstrap effectue aussi cette copie automatiquement si le chemin USB lui est fourni.

### B. Avancé : intégration pendant l'installation officielle manuelle

Après l'étape 2, suivre le manuel officiel pour préparer et monter les partitions du disque cible dans /mnt, dont l'ESP Apple préservée. Ne pas formater l'EFI originale. Générer puis vérifier la configuration de base, notamment utilisateur, bureau et bootloader :

```bash
sudo nixos-generate-config --root /mnt
sudo nano /mnt/etc/nixos/configuration.nix
```

Dans le dossier de la clé USB :

```bash
NVRAM="$(realpath ./wifi-nvram.txt)"
sudo nix --extra-experimental-features 'nix-command flakes' run \
  'tarball+https://github.com/emaxcs/nixos-macbookpro143/archive/refs/heads/main.tar.gz#bootstrap' \
  -- --root /mnt --full --country FR --nvram "$NVRAM"
sudo cat /mnt/etc/nixos/mbp143.nix
sudo nixos-install --flake path:/mnt/etc/nixos#macbookpro143
```

En France uniquement, ajouter `--fr-regrev 258` à la fin de la ligne du bootstrap contenant `--full --country FR --nvram "$NVRAM"` pour le système installé. Choix possibles 2, 5, 258, 514 ou 770. Aucun par défaut. La session live et le fichier USB restent inchangés. [Mesures et retour arrière](BCM43602-VHT80.md#gen31).

Omettre l'affectation et l'option NVRAM si inutiles. Le bootstrap prépare seulement ; la dernière commande officielle installe sur la cible montée et configure le bootloader. Redémarrer après succès. Raccourci explicite : `--root /mnt --full --country FR --install` (ajouter l'option NVRAM si nécessaire).

## 4. Ce que le profil complet intègre

| Matériel | Intégration automatique | Validation physique restante |
|---|---|---|
| T1 / Touch Bar | T1Bridge, GDM, Touch ID, SOCW | Veille longue et démarrage à froid |
| Audio Cirrus | Remplacement CS8409 construit depuis les sources verrouillées | Haut-parleurs, casque, micro, volume bas via audio du bureau |
| GPU Intel / AMD | Pilotes natifs, pile graphique activée ; pas de commutation forcée ni patch ACPI global | Accélération, commutation, écran externe |
| Wi-Fi / Bluetooth | Contournement brcmfmac, pays, NVRAM locale facultative ; Bluetooth natif activé | 2,4/5 GHz, DHCP/DNS, appairage et reprise |
| Clavier / Trackpad | applespi dans initrd, libinput | Touches, gestes, reprise |
| Énergie / Veille | SMC natif, contournement NVMe ciblé ; s2idle non forcé | Température, batterie, capot, veille répétée ; non résolue globalement |
| SSD / NVMe | NVMe natif et D3cold désactivé sur le contrôleur Apple uniquement | Boot, lecture/écriture, reprise, absence de gel |
| Webcam / Thunderbolt | UVC et Thunderbolt avec SXFP, configuration USB T1 ; pas de désactivation PCI globale | Caméra, ports, périphériques externes, reprise |

Le profil complet est réservé au modèle indiqué. Pour le secours seul, choisir `--wifi` (pilote standard avec contournement WPA). Pour migrer depuis un flake existant, comparer les options puis importer `mbp143.nixosModules.full` à la place du module par défaut. Ne pas conserver d’options contradictoires. Le pilote radio externe requiert un noyau acceptant les modules non signés. Ne pas désactiver les protections.

Le fichier privé est copié en /etc/nixos/mbp143-wifi.nvram et entre dans le store lisible localement. Ne jamais le commiter ni le publier dans un cache public.

### Chemins réels NixOS

Le module NixOS ne modifie pas `/lib/firmware` du système. Il crée un
paquet de firmware contenant les deux noms `brcmfmac43602-pcie.txt` et
`brcmfmac43602-pcie.Apple Inc.-MacBookPro14,3.txt`, puis utilise
`hardware.firmware = lib.mkBefore [ ... ]`. NixOS les agrège avec
linux-firmware dans le store et les compresse selon le noyau (zstd
par défaut ici). Le premier paquet a priorité. Le noyau consulte
`/sys/module/firmware_class/parameters/path` pour l'emplacement exact.
Le sauvetage USB ne modifie que temporairement ce chemin via /run,
puis restaure sa valeur. `cfg80211.ieee80211_regdom=FR` est également
déclaré dans les paramètres de démarrage et le modprobe.d NixOS ;
le paquet wireless-regdb est activé.

```bash
cat /sys/module/firmware_class/parameters/path
find "$(cat /sys/module/firmware_class/parameters/path)/brcm" -name 'brcmfmac43602-pcie*'
iw reg get
iw phy
iw dev
```

Les bandes doivent être confirmées sur la carte réelle, puis association
à un réseau 5 GHz, DHCP/DNS et reconnexion après un redémarrage.
Si la commande iw n'existe pas dans l'ISO, le script tente le paramètre
cfg80211 lors du rechargement; si le module est occupé, il échoue avec
une indication pour le paramètre de boot, sans forcer le déchargement.

Redémarrer, vérifier le Wi-Fi sans clé USB et conserver l'ancienne génération.
L'option temporaire du script disparaît au redémarrage ; seule la configuration
NixOS déclarative persiste. Si aucun Wi-Fi n'est disponible après le redémarrage,
réutiliser la clé USB.

## 5. Contrôles de premier démarrage, mises à jour et retour arrière

```bash
mbp143-health
uname -r
lspci -nnk
lsusb
nmcli device status
iw reg get
iw dev
cat /sys/power/mem_sleep
```

Tester chaque ligne du tableau et conserver la précédente génération. Consulter la [checklist physique](https://github.com/emaxcs/nixos-macbookpro143/blob/main/docs/VALIDATION.md) ; éviter l'ALSA brut et le rechargement iBridge à chaud.

Ne mettre à jour qu'après vérification de la CI et de la qualification de la version :

```bash
cd /etc/nixos
# Inspect the current snapshot before preparing a separate upgrade.
nix flake metadata --no-update-lock-file path:/etc/nixos
nix build --no-link --no-update-lock-file path:/etc/nixos#nixosConfigurations.macbookpro143.config.system.build.toplevel
```

Si la construction échoue, ne pas préparer la génération. Si le démarrage ou le matériel régresse, sélectionner la précédente génération au menu de démarrage et restaurer le projet précédent et son lock avant une nouvelle construction. Ne pas supprimer l'ancienne génération. Le rollback ne restaure ni données personnelles, ni ESP effacée, ni firmware changé. Aucune mise à jour sans surveillance n'est activée ; ne pas changer system.stateVersion simplement pour mettre à jour.

## 6. Origine et licences


- Linux `feature.h` dans les versions 6.12.123, 6.18.70, 7.3.10, 7.4 :
  FWSUP est l'index 13 (0x2000). Ce paramètre n'est pas présumé stable sur les
  nouveaux noyaux ; script et module refusent les séries non auditées.
- [Rapport BCM43602 14,3](https://github.com/animatek/macbook-bcm43602-linux)
  (MIT) : contournement WPA rapporté. Aucun fichier de calibration copié.
- [linux-firmware WHENCE](https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git/tree/WHENCE) :
  téléchargement facultatif direct sur macOS.

- La CI vérifie sa construction, extraction, intégrité, syntaxe et les
  options NixOS. L'association, DHCP, DNS, navigation, 2,4/5 GHz et reconnexion
  après reboot exigent l'essai sur MacBook réel.

La première installation n'est pas intégralement hors ligne : la clé
sert à rendre le réseau opérationnel avant que NixOS télécharge ses paquets.

Référence privée communautaire (non redistribuée) :
https://github.com/nohzafk/omarchy-macbookpro-t1/blob/8e479f0af82d16f47de811bef6e1a5cfd7d8c5f8/firmware/brcmfmac43602-pcie.txt
SHA-256 : b109f3e6663b0e888c2559e36f7e0109f2a3a6b9765786d11f849f16d4b32d06.
Origine documentée : https://gist.github.com/MikeRatcliffe/9614c16a8ea09731a9d5e91685bd8c80.

Source NixOS exacte : https://github.com/NixOS/nixpkgs/blob/a70507a5bf7d2cf17e49402ec3da4471a4d2867d/nixos/modules/services/hardware/udev.nix.
