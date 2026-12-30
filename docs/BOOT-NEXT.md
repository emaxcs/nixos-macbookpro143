# systemd-boot, Apple EFI et OpenCore / Apple EFI and OpenCore

## Français

Les profils base et full conservent le choix du chargeur de la machine.
Avec systemd-boot, lancer `sudo mbp143-boot-target` pour inspecter la cible.
Le programme vérifie la partition EFI montée à l'emplacement configuré,
son identifiant GPT et le chemin exact du chargeur. Les icônes EFI ne
permettent pas de distinguer de façon fiable les chargeurs.

- Linux seul avec systemd-boot déjà prioritaire ou autre chargeur (GRUB par exemple) : garder les réglages existants.
- Double démarrage Apple ou OpenCore : tester le choix ponctuel avec
  `sudo mbp143-boot-target schedule` uniquement après avoir vérifié le chemin
  de secours vers macOS. Cette commande écrit BootNext. Vérifier après
  redémarrage avec `bootctl status` que le chargeur courant est systemd-boot.
- Aucune entrée compatible ou plusieurs entrées identiques : aucune création
  ni suppression automatique. Examiner localement `sudo efibootmgr -v`.
  Ne pas publier les identifiants. Le chemin de secours BOOTX64.EFI est exclu.

Après qualification, option dans la configuration de la machine uniquement :

```nix
hardware.macbookpro143.preferSystemdBootNext = true;
```

Prérequis : profil activé, systemd-boot et autorisation NixOS
`boot.loader.efi.canTouchEfiVariables`. Le service programme une fois
par démarrage NixOS. Une sélection BootNext existante est conservée.
OpenCore peut rediriger ces variables. Un changement ultérieur par macOS
ou le firmware reste possible. Désactiver l'option pour arrêter la programmation.
Une sélection déjà programmée reste valable pour le prochain démarrage.
Une entrée créée manuellement reste présente après consommation de BootNext.

## English

Base and full preserve the host bootloader. With systemd-boot run
`sudo mbp143-boot-target` for read-only inspection. The tool matches the
configured mounted FAT ESP by GPT partition ID and exact loader path.
Keep defaults for GRUB or an already preferred systemd-boot. On Apple
dual boot or OpenCore, check the macOS recovery path before testing
`sudo mbp143-boot-target schedule` once. This writes BootNext. Verify the
current loader with `bootctl status` after reboot. Missing or ambiguous
entries require local review with `sudo efibootmgr -v`. Keep IDs private.
No entries are created or deleted. Fallback BOOTX64.EFI is excluded.

The opt-in setting above requires the enabled profile, systemd-boot and
NixOS EFI write permission. It schedules once per NixOS boot and preserves
pending selections. OpenCore may redirect writes and firmware or macOS
may change the selection later. Disable the option to stop scheduling.
Pending BootNext survives until consumed. Manually created entries persist.
