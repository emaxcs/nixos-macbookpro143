# BCM43602 FEM control — MacBookPro14,3

## Correctif

Le BCM43602 (PCI 14e4:43ba, sous-système Apple 106b:0173) du MacBookPro14,3 exige le bit 4 de ChipCommon.chipcontrol pour sélectionner le chemin de commande FEM discret utilisé par le RF 5 GHz. Un reset d'alimentation PCI peut effacer ce bit. Le firmware 7.35.177.61 ne le restaure pas systématiquement après ce reset.

Le correctif restaure ce bit avant le passage au cœur ARM CR4 et donc avant le téléchargement du firmware. Il ne modifie aucun paramètre de puissance, de calibration, de pays ou de canaux dans la NVRAM.

Le sous-système peut apparaître comme 0x0173 au démarrage ou 0x0157 après un reset PCI. Le garde DMI limite l'intervention au MacBookPro14,3. Les autres cartes BCM43602 et les autres Mac ne sont pas modifiés.

## Vérification

Le helper vérifie :
- l'identité BCM43602 / PCI 14e4:43ba ;
- le sous-système Apple 106b:0157 ou 106b:0173 ;
- le modèle DMI MacBookPro14,3 ;
- la disponibilité du registre ChipCommon ;
- le readback du bit 4 après écriture.

Le patch ne touche pas à `firmware.c`, `brcmf_fw_nvram_strip()`, au fichier NVRAM, au décodage D11 ou à la réglementation cfg80211. Ces chemins ne sont pas la cause du bit FEM perdu après reset.

## Portage

Le correctif source est dans `packages/mbp143-fem.h` et son insertion dans `packages/brcmfmac-fem.patch`. Le script `portable/wifi.sh` prépare un arbre brcmfmac séparé et compile le module contre les en-têtes exacts du noyau ciblé. Ne pas installer le module produit avant validation de compilation et tests sur la machine.

Référence technique : [patch v3 Linux wireless — restore FEM control pin mode on Apple BCM43602](https://lore.kernel.org/linux-wireless/20261101172011.1591620-1-dolph-in@yandex.ru/).
