# Observation S3 / Early S3 status

FR — Sonde de laboratoire GPL-2.0-only pour MacBookPro14,3 et Linux 6.18.70.
Compilation seule avec `nix build --offline --no-link path:.#early-wake-lab`.
Aucune installation ni activation par le profil. Ne pas charger sans accord.
Le point de trace de fin de suspension ACPI précède la remise à zéro des GPE dans
drivers/acpi/sleep.c. La sonde lit les états fixes et GPE via ACPICA et reporte
la journalisation après la reprise. Un événement actif peut être secondaire.
Les compteurs lus après reprise ne reflètent pas nécessairement cet état.
La sonde reste non testée sur le matériel. L’exécution à ce stade de reprise
présente un risque de blocage et peut modifier les délais observés.

EN — Build-only GPL-2.0-only observer for MacBookPro14,3 on Linux 6.18.70.
The profile never installs or loads it. Loading requires explicit approval.
On the acpi_suspend end tracepoint, before Linux clears GPE status, it reads
ACPICA fixed and GPE status. Logging is deferred to PM_POST_SUSPEND. Fixed
bits report -1 on read errors. A pending enabled GPE is a lead, not proof.
Multiple devices may share one GPE. Firmware may have already cleared events.
No hardware test yet. Early resume instrumentation can hang or perturb timing.
