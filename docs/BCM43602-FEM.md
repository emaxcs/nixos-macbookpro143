# BCM43602 PCIe - Linux FEM control

[Linux dab5da625c6c682d4d2e8f2654c4a23a6626c824](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/commit/?id=dab5da625c6c682d4d2e8f2654c4a23a6626c824)
· [Discussion v3](https://lore.kernel.org/linux-wireless/20261101172011.1591620-1-dolph-in@yandex.ru/)
· [Diff ISC](../packages/linux-dab5da625c6c.patch)
· [Kbuild](PORTABLE.md)
· [Essais antérieurs / Historical tests](S3-FIELD-TEST.md)

## Français

Sergey Armodin a proposé la v3 le 2 novembre 2026 (heure locale). Le commit du
24 novembre est dans l’historique de Linux principal. Il modifie uniquement
`drivers/net/wireless/broadcom/brcm80211/brcmfmac/pcie.c`. La sélection
des broches du frontal radio peut être perdue après coupure de l’alimentation
de la puce pendant S3. Un scan peut encore voir le 5 GHz alors que l’association
échoue avec le statut 16. Ce symptôme seul ne démontre pas la cause.

Avant de télécharger le firmware, le pilote PCIe identifie la puce BCM43602,
puis vérifie le fournisseur de sous-système Apple (106b) et les identifiants
0157, 015a ou 0173. La carte 14e4:43ba du 14,3 peut annoncer 0157 après
réinitialisation au lieu de 0173. L’amont ne filtre ni le DMI ni le seul
identifiant PCI 43ba. Il sélectionne ChipCommon et positionne le bit 4 de
`chipcontrol` seulement si nécessaire. Le code reprend ensuite sur ARM CR4.
Aucun reset supplémentaire. Aucune modification du firmware ou de la NVRAM.

Le diff Linux remplace `brcmfmac-fem.patch` et `mbp143-fem.h`, y compris
leurs gardes DMI, contrôle de fenêtre PCI et relecture spécifiques. La branche
distante expérimentale ajoutait 0157 mais conservait le DMI et la relecture.
Le chargeur commun [fem.sh](../portable/fem.sh) vérifie la présence exacte
du correctif par application inverse à blanc. Un portage divergent détecté
bloque la construction. En son absence, application sans fuzz. Les quatre
archives épinglées exigent le rétroportage, y compris 7.4. La branche Linux
principale a été contrôlée au niveau du fichier uniquement.

Le correctif BTM local traite les réponses de transition BSS vers le point
d’accès courant. FEM ne modifie pas ce chemin. Son utilité isolée reste
à mesurer. Les traces VHT80 ne corrigent pas le décodage des canaux et ne
sont pas activées. Les essais PME concernent le réveil PCIe, séparément.

## English

Sergey Armodin's v3 was posted on 2 November 2026 local time and committed
on 24 November. The change is in mainline history and affects only brcmfmac
`pcie.c`. A chip power loss during S3 may clear the RF front-end selection.
5 GHz scans may still work while association fails with status 16.

Before firmware download the BCM43602 PCIe path checks Apple subsystem vendor
106b and IDs 0157, 015a or 0173. The 14e4:43ba card on a 14,3 can temporarily
report 0157 after reset. There is no DMI or 43ba-only test. The helper selects
ChipCommon and sets bit 4 of `chipcontrol` only when clear, then the caller
selects ARM CR4. No extra reset or firmware modification is involved.
The Linux diff replaces the local FEM patch and header, including their
PCI window check and readback. The alternative branch retained DMI checks.
Nix and Kbuild use the same zero-fuzz backport. The helper checks native
support by a reverse dry run and rejects detected divergent implementations.

All four pinned tarballs need the backport. Mainline was checked at source
level only. Local BTM handling concerns BSS transition responses to the
current AP. Its independent benefit needs an A/B test. VHT80 traces provide
no demonstrated channel fix. PCIe PME wake experiments remain separate.

## Qualification / Validation

```bash
nix build --no-link path:.#brcmfmac-fem-lab
nix build --no-link path:.#portable{,-lts612,-stable73,-latest}
python3 -m unittest discover -s tests -p test_fem.py
```

| Sources | FEM natif / native | Action |
|---|---|---|
| 6.12.123, 6.18.70, 7.3.10, 7.4 | Non / No | Linux backport |
| Mainline pcie.c | Oui / Yes | Aucun changement / unchanged |

Les mesures GEN 10 portent sur l’ancien code. Après accord, vérifier le module
chargé, l’association et la passerelle sur 2,4 et 5 GHz avant et après S3
sur batterie puis secteur. Relever les statuts 16, motifs 12 et délais msgbuf.
Le message de débogage indique une tentative d’écriture, sans confirmation.
Une reprise à chaud sans téléchargement échappe à ce correctif. Conserver
la génération précédente pour revenir en arrière.

GEN 10 measurements used the previous implementation. After approval, check
the loaded module, association and gateway on both bands before and after
S3 on battery and AC. Record status 16, reason 12 and msgbuf timeouts.
Debug output reports an attempted write only. Hot resume without firmware
download bypasses this code. Keep the previous generation for rollback.

### Résultats locaux / Local results

Compilation Kbuild avec `KCFLAGS=-Werror` réussie pour brcmfmac sur
6.12.123, 6.18.70, 7.3.10 et 7.4.0. Alias PCI 14e4:43ba, dépendances et
vermagic vérifiés. Le profil NixOS complet reste limité à 6.18.70.
Aucun module chargé pour ces contrôles. Aucun S3 matériel avec ce diff.

Kbuild passed with `KCFLAGS=-Werror` for brcmfmac on 6.12.123, 6.18.70,
7.3.10 and 7.4.0. Module names, PCI aliases, dependencies and vermagic
were checked. Full NixOS targets 6.18.70 only. No driver loading or S3
hardware test was performed. The mainline helper passed an isolated C
test with simulated registers. This does not qualify a mainline kernel.
