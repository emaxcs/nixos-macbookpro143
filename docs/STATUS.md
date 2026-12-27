# Consolidation du 27 décembre 2026 / Consolidation results

[Matériel et limites / Hardware evidence](HARDWARE.md) · [Migration et rollback / Migration and rollback](GEN8.md) · [Kbuild](PORTABLE.md)

| Linux | Patch sans fuzz / no fuzz | Nix T1, CS8409 ± GPIO, SXFP | Make, vermagic, DESTDIR | Machine |
|---|---|---|---|---|
| 6.12.123 | OK | OK | OK | Non testée / untested |
| 6.18.70 | OK | OK | OK | GEN 7 partielle / partial. GEN 8 en attente / pending |
| 7.3.10 | OK | OK | OK | Compilation seule / build only |
| 7.4.0 | OK | OK | OK | Compilation seule / build only |

Vingt sorties vérifiées localement. Les versions 7.x utilisent les adaptations de contexte HDA. Les décalages de ligne restent visibles. Avertissements de corps vide dans les macros de diagnostic audio amont sur 6.12. Aucun module candidat chargé. Les contrôles locaux couvrent le profil, les résolutions, les transitions HID, les gardes GPIO et SXFP, le script SOCW simulé et la préparation hors ligne. CI distante non lancée.

Twenty local outputs verified. The 7.x HDA headers require context adapters. Line offsets remain visible. Upstream audio debug macros emit empty-body warnings on 6.12. No candidate modules have been loaded. Local tests cover profile evaluation, resolution, HID lifecycle, GPIO and SXFP guards, simulated SOCW and offline staging. Remote CI has not run on this revision.
