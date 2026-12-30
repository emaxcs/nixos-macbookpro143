# Consolidation du 27 décembre 2026 / Consolidation results


[FEM Linux dab5da625c6c](BCM43602-FEM.md) - essais matériels à refaire / hardware retest pending.

[Touch ID T1](TOUCH-ID.md) · Expérimental dans full, désactivé dans base / Experimental in full, disabled in base.
[Matériel et limites / Hardware evidence](HARDWARE.md) · [Migration et rollback / Migration and rollback](GEN8.md) · [Kbuild](PORTABLE.md)

| Linux | Patch sans fuzz / no fuzz | Nix T1, CS8409 ± GPIO, SXFP | Kbuild incl. brcmfmac, vermagic, DESTDIR | Machine |
|---|---|---|---|---|
| 6.12.123 | OK | OK | OK | Non testée / untested |
| 6.18.70 | OK | OK | OK | [4 reprises courtes / short resumes](S3-FIELD-TEST.md) |
| 7.3.10 | OK | OK | OK | Compilation seule / build only |
| 7.4.0 | OK | OK | OK | Compilation seule / build only |

Le profil complet est limité à Linux 6.18.70. Les autres versions sont des cibles de compilation. Les adaptations HDA 7.x et les décalages de ligne restent visibles, sans fuzz. Les macros audio amont sur 6.12 émettent des avertissements de corps vide. La CI vérifie aussi le profil et les gardes HID, GPIO, SOCW, SXFP, BTM et FEM.

The full profile targets Linux 6.18.70 only. Other rows describe builds. HDA 7.x requires context adaptations. Line offsets are reported and patch fuzz is disabled. Upstream audio macros emit empty-body warnings on 6.12. [CI results by revision](https://github.com/emaxcs/nixos-macbookpro143/actions) cover software checks only.
