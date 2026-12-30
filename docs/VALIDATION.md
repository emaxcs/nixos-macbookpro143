# Qualification et rollback physique

Pour le profil complet, vérifier le mot de passe avant toute inscription, puis le refus d’un doigt inconnu et le retour au mot de passe. Conserver une génération fonctionnelle et le verrou de la configuration précédente. Le mode HID historique et T1Bridge sont exclusifs.

For full, verify password access before enrollment, then unknown-finger rejection and password fallback. Keep a working generation and its configuration lock. If needed, select that generation at boot and restore its configuration before rebuilding. Historical HID and T1Bridge are mutually exclusive. [Touch ID](TOUCH-ID.md#gnome-touch-id) · [EFI](BOOT-NEXT.md)

[Protocole bilingue, collecte par cycle et seuils d’arrêt / Bilingual procedure, per-cycle capture and stop criteria](GEN8.md) · [Matrice / Matrix](HARDWARE.md)

## Avant toute migration

- Sauvegarde vérifiée des données, macOS/OCLP et ESP Apple vers un autre support ; possibilité réelle de restauration.
- Tester d'abord l'environnement depuis une installation NixOS externe ; vérifier l'ESP utilisée, sans effacer l'originale.
- Clavier USB disponible ; ancienne génération sélectionnable au démarrage.
- Vérifier le modèle exact, l'état T1 05ac:8600 ; 05ac:1281 = mode récupération, ne pas charger le pilote.
- Ne pas tester sur machine principale tant que la compilation stable et les contrôles ne sont pas verts.

## Checklist pour chaque génération

Conserver un journal par noyau, révision Nixpkgs, révisions pilote, date, modèle GPU, résultat et durée. Ne pas publier les adresses MAC ni numéros de série.

| Test | Critère de passage |
|---|---|
| Démarrage froid x3 | Clavier, trackpad, écran, charge, SSD accessibles |
| Diagnostic mbp143-health | DMI exact, T1 normal, garde ACPI à 1 si module actif |
| Touch Bar x3 reboot | Esc, F1–F12, luminosité/média, Fn, webcam simultanée |
| Wi-Fi | 2,4 et 5 GHz, reconnexion après veille, adresse non placeholder |
| Audio | modinfo résout le module de remplacement ; vérifier sorties et micro via PipeWire/volume bas ; jamais hw:0,0 en direct |
| GPU | Écran interne, moniteur externe, accélération, température raisonnable |
| USB-C | Charge, transfert USB 2/3 et Thunderbolt si disponibles avant/après veille |
| Veille | Tester 10 cycles courts, puis 30 min et une nuit ; vérifier GPU, Wi-Fi, USB-C et Touch Bar à chaque reprise |
| Arrêt et démarrage | Aucun blocage systemd, aucun worker udev/système en état D persistant |
| Autonomie | Mesurer décharge à charge comparable, écran et applications identiques ; comparer à la génération témoin |
| Retour arrière | Redémarrage sur génération précédente ; fonctionnalités antérieures retrouvées |

Exemples de commandes en lecture seule :

```bash
cat /sys/class/dmi/id/product_name
lsusb -d 05ac:8600
lspci -nnk
mbp143-health
uname -r
modinfo -n apple_ibridge
modinfo -n apple_touchbar
modinfo -n snd_hda_codec_cs8409
journalctl -b -k -p warning
cat /sys/power/mem_sleep
```

Pour inspection audio, ne pas supposer que le nom de module signifie remplacement effectif : comparer le chemin avec le package dans la génération et le contrôle de résolution CI. Ne pas charger/décharger le pilote iBridge à chaud. En cas de blocage, revenir à la génération connue fonctionnelle via menu du bootloader. Si la Touch Bar empêche l'accès au menu, utiliser le clavier USB.

Au besoin désactiver la fonction expérimentale dans la config, construire puis sélectionner la génération réparée. Une génération précédente ne restaure ni ESP ni firmware ni fichiers personnels.

## Validation CI vs physique

La CI teste des dérivations et des fixtures, pas un vrai GPU ni des amplificateurs. Une matrice rouge implique nouvelle analyse et pas de promotion de la révision concernée. L'activation des séries 7.x est bloquée dans le profil v0.1 ; après compilation et qualification physique de la série, faire évoluer explicitement cette règle lors d'une version ultérieure.
