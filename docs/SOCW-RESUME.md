# T1 SOCW · Linux 6.18 · expérimental / experimental

## Preuves / Evidence

Le chemin ASOC a été relu dans sysfs. L'archive privée SSDT8.dsl contient une méthode SOCW sérialisée à un argument sous ASOC, avec des appels MBOX. Lors d'un essai manuel historique, SOCW(0) puis SOCW(1) ont renvoyé 0x0 autour d'une vraie S3. OLED, tactile, Fn et audio ont fonctionné. Une autre reprise a laissé la Touch Bar fonctionnelle et le Wi-Fi déconnecté. Risque de blocage firmware. Aucun essai automatique sur le matériel dans cette révision.

Sysfs confirms ASOC. Archived SSDT8 contains the serialized one-argument SOCW method calling MBOX. Historical manual calls returned 0x0 around a real S3 and the user confirmed OLED, touch, Fn and audio. Wi-Fi disconnected on another wake with a working Touch Bar. Firmware hangs remain possible. Automated sequencing requires a new physical trial.

## Intégration / Integration

```nix
hardware.macbookpro143 = {
  enable = true;
  experimentalAcknowledged = true;
  touchbar.enable = true;
  touchbar.socwResume = true;
};
```

[Module](../modules/touchbar.nix) · [Script](../scripts/t1-socw-sleep-hook.sh) · [Tests](../tests/test_t1_socw.py) · [systemd](https://www.freedesktop.org/software/systemd/man/253/systemd-suspend.service.html)

L'ancien hook inversait les arguments pre/post et suspend. La source Nix visait un répertoire de paquet au lieu de l'exécutable. Les hooks parallèles de systemd ne garantissent pas l'annulation en cas d'erreur. Le drop-in de systemd-suspend.service fournit désormais ExecStartPre et ExecStopPost. La commande principale reste celle de systemd. La deuxième commande s'exécute aussi en cas d'abandon de la veille. Seul un pré-appel réussi du même INVOCATION_ID autorise le post-appel. Un verrou exclut les écritures concurrentes du script. Ne lancer aucun autre client acpi_call pendant l'essai.

The old hook reversed the systemd phase and action, and Nix targeted a package directory. The new drop-in wraps the original suspend command with ExecStartPre and ExecStopPost, including cleanup after aborted sleep. The second call requires a successful pre for the same service invocation. A lock serializes this script only. Avoid other acpi_call clients during the trial.

Gardes / guards: MacBookPro14,3, Linux 6.18, deep, APP7777:00 at `\_SB_.PCI0.XHC1.RHUB.ASOC`, skip_acpi_power=1, acpi_call for the selected kernel. Method `\_SB_.PCI0.XHC1.RHUB.ASOC.SOCW`, pre 0x0, post 0x1. Le script ne modifie aucun fichier firmware. / No firmware file writes.

Un échec de pré-appel bloque la commande de veille. Un échec du post-appel conserve le marqueur et bloque le prochain essai. Arrêter la campagne et revenir au témoin. Désactiver socwResume et reconstruire avant un redémarrage autorisé. Aucun rebind ni appel manuel.

Pre failure blocks suspend. Post failure retains the marker and blocks another trial. Stop testing, disable socwResume and return to the control generation on an approved reboot. Never rebind HID or repeat the calls manually.
