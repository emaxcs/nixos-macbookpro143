# Historique GEN 7 à 9 / Historical lab profiles

Pour une nouvelle installation, utiliser [le guide actuel](OFFLINE.md). For new installations, use the [current guide](OFFLINE.en.md).

## Français

GEN 7 désigne ici le témoin local sous Linux 6.18.70. GEN 8 désigne le protocole candidat. Le numéro attribué par NixOS dépend des générations existantes. La version Git du projet est indépendante. L'archive publique v0.1.0-alpha.1 est un ancien kit Wi-Fi. Cette archive historique n’est plus distribuée. Ses guides et son code précèdent ces correctifs.

Les deux anciens hôtes évalués produisent le même système GEN 7. Leurs flake et lock pointent sur l'alpha. Deux surcharges locales remplacent les paquets T1 et audio, une troisième recette ajoute SXFP. Le patch HID est déjà identique à celui de main. Un autre nom de dossier ne suffit donc pas. Le nouveau profil importe l'arbre Git archivé, garde les entrées de la machine, active explicitement SXFP déjà présent et ajoute SOCW. La récupération audio est celle du module pour le noyau sélectionné.

Le bootstrap d'une installation neuve copie désormais le projet utilisé dans `mbp143-source`. Le template attend ce voisin. Le lock épingle les dépendances, le répertoire local reste modifiable. Conserver ensemble la révision Git, l'arbre et le lock. Vérifier le diff avant de remplacer cet arbre lors d'une mise à jour. Un simple `flake update` ne le met pas à jour.

## English

GEN 7 is the local Linux 6.18.70 control. GEN 8 names the proposed trial. NixOS assigns the actual generation number independently of the project release. The v0.1.0-alpha.1 rescue ZIP predates this work. That historical archive is no longer distributed.

Both old hosts evaluate to the same GEN 7 system. They pin the alpha archive and override audio and T1 locally, adding a separate SXFP recipe. The HID patch already matches main. The new host consumes a committed snapshot with the selected kernel's audio recovery, retains SXFP and adds SOCW. Fresh bootstrap copies the selected tree into the adjacent `mbp143-source` directory. Keep that tree, its Git revision and the dependency lock together. Review and replace the snapshot explicitly when upgrading. Updating the lock alone leaves local code unchanged.

## Construction isolée / Isolated build

Depuis le dépôt propre sur la machine de référence uniquement. Le script exige les quatre fichiers lisibles du profil historique et ignore les anciennes recettes. Les imports locaux supplémentaires doivent être adaptés manuellement. Garder la copie privée hors Git et du cache public. Le store local est lisible par les utilisateurs locaux.

From a clean checkout on the reference host only. The script copies configuration.nix, hardware-configuration.nix, mbp143.nix and local calibration, excluding old recipes. Review extra local imports first. Never publish the host tree, its closure or calibration. Local store files are readable by other local users.

```bash
host=$(bash scripts/prepare-gen8.sh /etc/nixos) || exit 1
cat "$host.revision"
nix build --no-update-lock-file --out-link "$host.system" \
  "path:$host#nixosConfigurations.macbookpro143.config.system.build.toplevel"
nix store diff-closures /run/booted-system "$host.system"
bash qualification/verify-gen8.sh "$host.system"
```

Le précontrôle exige le même noyau et les mêmes paramètres, le bon modèle, les deux commandes du service, les modules attendus, leur vermagic et une marge de 8 Mio en plus du noyau et de l'initrd. Il ne garantit pas les écritures temporaires du chargeur. Vérifier séparément la présence de l'entrée GEN 7 et de la sauvegarde EFI. Ne jamais nettoyer automatiquement l'ESP.

Preflight requires matching kernel and parameters, correct DMI, both service commands, module resolution and vermagic, and 8 MiB beyond the kernel and initrd. Temporary bootloader writes are still possible. Check the GEN 7 entry, Apple firmware and EFI backup separately. Never auto-prune the ESP.

**Uniquement après accord pour l'installation au démarrage / Only after explicit staging approval**

```bash
sudo nixos-rebuild boot --flake "path:$host#macbookpro143"
```

Attendre un accord distinct pour redémarrer. En cas d'erreur d'installation, rester dans la session courante et vérifier les entrées avant tout redémarrage. Pour revenir au témoin, choisir GEN 7 dans systemd-boot. Pour abandonner SOCW seul, retirer l'import gen8.nix et conserver explicitement `power.alpineRidgeSxfp = true` dans le profil témoin consolidé. Retirer les options audio, Touch Bar et SXFP pour revenir aux modules de distribution après reconstruction et redémarrage autorisés. Ne pas supprimer la NVRAM nécessaire au Wi-Fi. Les fichiers d'origine restent intacts.

Wait for separate reboot approval. If staging fails, stay in the running session and verify boot entries first. Select GEN 7 in systemd-boot to roll back. To isolate SOCW, remove gen8.nix and keep `power.alpineRidgeSxfp = true` explicitly in the consolidated control. Disable audio, Touch Bar and SXFP to restore distribution drivers on an approved rebuild and reboot. Preserve required Wi-Fi calibration. Keep the original host and backups.

## Campagne / Field procedure

Créer un répertoire privé par cycle. Lancer la première commande avant une seule veille surveillée et la deuxième au réveil. Utiliser la même révision pour les deux. Sur les distributions avec Python, remplacer `nix run path:.#qualify --` par `python3 qualification/cycle.py`. Ajouter `--gateway` aux deux commandes pour un seul ping local par relevé.

Use a new private directory per cycle. Run the first capture before one supervised sleep and the second on return using the same revision. Python users can replace the Nix invocation as shown above. Optional `--gateway` on both calls sends one local gateway probe per snapshot.

```bash
umask 077
trial=$(mktemp -d)
nix run path:.#qualify -- before "$trial/state" > "$trial/before.json"
# Pause. Une veille autorisée et surveillée / One approved supervised sleep.
nix run path:.#qualify -- after "$trial/state" > "$trial/report.json"
```

Le fichier state identifie le démarrage et reste local. Une valeur null indique une mesure absente. Une commande PipeWire en échec peut indiquer une session inaccessible. Le délai mesure le premier marqueur ACPI de retour jusqu'à la sortie noyau, sans mesurer le temps jusqu'au bureau. Compléter au chronomètre. Aucun message ou compteur ne valide la réponse physique.

The state file contains a private boot identifier. Null indicates missing evidence. PipeWire queries can fail when session access is restricted. Wake timing covers the low-level ACPI return marker to kernel suspend exit. Time desktop readiness separately. Counters cannot establish physical response.

Pour le Wi-Fi, comparer `frequency_mhz` et `signal_dbm` avant et après. Ajouter `--gateway` aux deux commandes pour tester la passerelle. Rejouer le [journal Wi-Fi](S3-FIELD-TEST.md) pour mesurer `first_connection_s` depuis la sortie de veille noyau (depuis le démarrage pour la phase boot). Ce délai mesure l’association déclarée par le supplicant. La route et la passerelle peuvent revenir plus tard. Une connexion obtenue via un autre profil ne valide pas le profil testé.

Compare `frequency_mhz` and `signal_dbm` before and after wake. Pass `--gateway` to both commands for a gateway probe. Replay the [Wi-Fi journal](S3-FIELD-TEST.md) to measure `first_connection_s` from kernel suspend exit (from boot in the boot phase). This is the supplicant connection event. Routing and gateway access may follow later. Fallback to another profile does not validate the test profile.

1. Démarrage froid, puis paliers cumulés de 1, 3, 5, 10 et 20 cycles. Refaire sur secteur et batterie puis tester 30 minutes et une nuit. Aucune boucle automatique. / Cold boot, then cumulative checkpoints at 1, 3, 5, 10 and 20 cycles. Repeat on AC and battery, then 30 minutes and overnight. No unattended loop.
2. À chaque réveil, exiger un cycle deep complet, une paire SOCW, iBridge et HID, Wi-Fi associé et réseau local, PCI et IRQ cohérents. Vérifier OLED, tactile, Fn, clavier et trackpad. Écouter à faible volume avec PipeWire, enregistrer puis écouter le micro localement. Tester le jack avant/après insertion et retrait, puis USB-C et Thunderbolt. / Check one complete deep cycle, paired SOCW, iBridge, HID, Wi-Fi and LAN, PCI and IRQs. Physically check the display, touch, Fn, keyboard, trackpad, quiet speaker playback, local mic recording and playback, jack routing and USB-C/Thunderbolt.
3. Arrêter au premier échec, réveil multiple, Oops, WARN, timeout ou perte d'un périphérique. Conserver les relevés privés. Aucun rebind, reset PCI ou appel ACPI manuel. / Stop at the first fault, multiple wakes, Oops, WARN, timeout or lost device. Retain private reports. Never rebind HID, reset PCI or call ACPI manually.

| Cycle | AC / BAT | Durée / time | SOCW | OLED / Fn / touch | HP / mic / jack | Wi-Fi / LAN | PCI / USB / TB | WARN / Oops | Décision / decision |
|---|---|---|---|---|---|---|---|---|---|
| 1 | — | ~3 s S3 | 1 + 1 | OK global | audio OK, mic/jack — | LAN +60 s, perte / loss +90 s | 2 xHCI reinit | 0 / 0 | [Arrêt / stop](S3-FIELD-TEST.md) |
| Essai séparé / separate trial | BAT | ~3,4 s S3 | 1 + 1 | — | — | 5 GHz échec / failed, 2,4 GHz +82,859 s | Wi-Fi D0 | 0 / 0 | [Profil retiré / profile removed](S3-FIELD-TEST.md) |

## Essai BTM isolé / Isolated BTM trial

Uniquement depuis le témoin GEN 8 sous Linux 6.18.70 sur le Mac de référence.
Le [candidat](../qualification/btm-candidate.nix) ajoute le pilote expérimental
dans `updates/`. La version standard reste dans `kernel/`. La construction
[de laboratoire](S3-FIELD-TEST.md) seule ne change aucun profil.
La copie pour cet essai perd ses symboles de débogage et est compressée en XZ.
Module non signé, incompatible avec une politique imposant les signatures.
Ne pas désactiver les protections. Les sources de l’hôte et le Nix Store
contiennent la calibration locale. Ne jamais publier ces sorties.

Only from the booted Linux 6.18.70 GEN 8 control on the reference Mac.
The explicit candidate places a stripped, XZ-compressed driver in `updates/`
and preserves the distribution driver in `kernel/`. The standalone lab build
does not enable it. The module is unsigned. Do not disable signature enforcement.
Keep the host and store outputs containing local calibration private.

```sh
host=$(bash qualification/prepare-btm.sh /etc/nixos) || exit 1
nix build --no-update-lock-file --out-link "$host.system" \
  "path:$host#nixosConfigurations.macbookpro143.config.system.build.toplevel"
bash qualification/verify-btm.sh "$host.system"
nix store diff-closures /run/booted-system "$host.system"
```

Le script `scripts/prepare-gen8.sh` seul conserve le profil GEN 8 standard. Les commandes
ci-dessus ne modifient pas le démarrage. Avant toute installation autorisée,
vérifier le maintien de la génération 8 et l’espace EFI. Après démarrage
autorisé, comparer la note ELF `.note.gnu.build-id` du module résolu avec
celle de `/sys/module/brcmfmac/notes/`. Tester cinq minutes sur chaque bande
en vérifiant la fréquence, puis un S3 surveillé après accord. Conserver les
événements tardifs. Au premier échec, arrêter les essais et sélectionner la
génération 8 au prochain démarrage autorisé. Aucun rechargement à chaud.

Running `scripts/prepare-gen8.sh` alone keeps the standard GEN 8 profile. These commands do not change
boot settings. Before any approved installation, check GEN 8 retention and EFI
space. After an approved boot, match the resolved module’s ELF build ID against
the running module’s sysfs note. Check frequency and test five minutes per band,
then one separately approved supervised S3. Keep late events. On failure stop
and select generation 8 at the next approved boot. Do not reload a live driver.
