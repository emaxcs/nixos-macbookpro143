# Qualification matérielle / Hardware evidence

MacBookPro14,3, Linux 6.18.70. Wi-Fi GEN 10 avant [FEM Linux](BCM43602-FEM.md) / Wi-Fi results predate the Linux FEM backport. [Mesures Wi-Fi / Wi-Fi evidence](S3-FIELD-TEST.md).

| Matériel / feature | Preuve et limite / evidence and limit |
|---|---|
| Démarrage / boot | Démarrage avec pilote FEM confirmé / boot with FEM driver confirmed |
| Installation | Template évalué, bootstrap simulé / evaluated template, simulated bootstrap. Installation neuve à refaire / fresh install pending |
| Wi-Fi au démarrage / boot | BCM43602 D0, pilote, lien, route et NVRAM vérifiés / verified |
| Wi-Fi après veille / resume | 3 × 5 GHz, 1 × 2,4 GHz réussis sur veilles courtes / short resumes passed. Durée prolongée inconnue / long sleep unknown |
| Bluetooth | Activé, non qualifié / enabled, untested |
| Haut-parleurs / speakers | GEN 7 après S3 confirmé / confirmed. Cycles répétés ouverts / repetition pending |
| Microphone | GEN 7 après S3 confirmé / confirmed. Refaire en capture continue / retest held capture |
| Casque / headphones | Insertion, retrait, micro et routage à tester / jack and routing untested |
| Touch Bar | GEN 8 fonctionnelle après un réveil / working after one wake, repetition pending |
| Touch ID | [GNOME](TOUCH-ID.md), inscription, rejet, suppression, sudo, Polkit et déverrouillage testés / enrollment, rejection, deletion, sudo, Polkit and unlock tested |
| T1 | USB 05ac:8600 et interfaces HID observés / observed. Reprise irrégulière / inconsistent resume |
| Clavier / keyboard | Fonctionnement initial rapporté / boot reported. FR, Fn et réveil à répéter / repeat layout and wake tests |
| Trackpad | Fonctionnement initial rapporté / boot reported. Gestes et reprise à répéter / retest gestures and wake |
| Luminosité / brightness | Non qualifiée / unqualified |
| GPU | Radeon présente, écrans et énergie non qualifiés / display and power unqualified |
| Thunderbolt | SXFP expérimental, trafic et branchement à chaud à tester / traffic and hotplug pending |
| USB-C | Réinitialisations xHCI observées, ports et charge à tester / resets observed, ports and charging pending |
| Suspension / suspend | deep observé, campagnes incomplètes / observed, incomplete campaigns |
| Reprise / wake | Pertes simultanées signalées / concurrent failures reported |
| Batterie / battery | Non qualifiée / unqualified |
| Thermique / thermal | Non mesurée / unmeasured |
| Autonomie / runtime | Non mesurée / unmeasured |
| macOS / OCLP | [BootNext](BOOT-NEXT.md) vers systemd-boot confirmé une fois / one successful boot via systemd-boot |

Le système construit sur cible fictive avec `--full` a fourni sept modules identiques à la machine de référence sous Linux 6.18.70. Le contrôle GDM a confirmé le mot de passe seul à la connexion et les deux méthodes au déverrouillage. Une installation physique reste nécessaire.

The synthetic full installation produced byte-identical CS8409, Thunderbolt, brcmfmac, t1_cfgsel, apple_t1_ncm, appletbdrm and uvcvideo modules compared with the reference machine. Offline GDM checks passed. Physical installation remains pending.

## Audio et T1 / Audio and T1

Le CS8409 relie le bus HDA Intel au codec secondaire CS42L83 et aux amplificateurs. Dans les deux variantes HDA, [le patch](../packages/cs8409-resume.patch) mémorise le masque et la direction GPIO après le premier setup. À RESUME ou RESTORE seulement, une différence lisible relance ce setup. Les données GPIO d'entrée peuvent varier et sont exclues. Un masque initial nul ou une lecture invalide interdit la récupération. Le chemin de succès réarme lecture, capture et casque. Un échec est journalisé puis le cache HDA suit son chemin normal. Aucun gain ajouté. Freeze et runtime PM ne justifient aucune réinitialisation. La référence reste celle du probe. Le test C vérifie la décision dans les deux en-têtes. Une perte son rapportée lors d'un troisième cycle concernait une autre campagne avec codec standard. La cause de chaque panne audio reste à distinguer.

Intel HDA drives a CS8409 bridge to the secondary CS42L83 and amplifiers. Both header variants compare the post-probe GPIO mask and direction only on system resume or restore. Invalid reads, missing baseline, unchanged state, runtime PM and thaw skip replay. A successful replay resets stream and headset setup flags. Errors fall through to normal cache handling. No gain changes. GEN 7 speaker and mic success does not settle repeated cycles or jack behavior. The third-cycle loss occurred in a separate stock-codec campaign.

Le [patch HID](../packages/t1-resume.patch) sépare la propriété du gestionnaire de son activité, libère la référence USB après le verrou, nettoie les références de probe en erreur, accepte le mode seul sur T1 et normalise le transfert d'un octet. La double insertion observée au rebind reste un motif d'interdiction de ce test. Une énumération USB ne prouve ni le fonctionnement du firmware, ni l'affichage. Voir [SOCW](SOCW-RESUME.md) et [l'audit des sources](RESUME-AUDIT.md).

The HID patch separates handler ownership and activity, releases USB references outside the lock, cleans up failed probes, permits a mode-only T1 interface and normalizes a one-byte mode write. Never repeat the live rebind that triggered a double insertion. Neither USB enumeration nor a resume callback proves display or firmware health.

## BCM43602 et Alpine Ridge / BCM43602 and Alpine Ridge

Dans Linux 6.18.70, [pcie.c](https://github.com/gregkh/linux/blob/v6.18.70/drivers/net/wireless/broadcom/brcm80211/brcmfmac/pcie.c) attend l'accusé D3 après avoir arrêté le bus logique. Au réveil, un masque d'interruptions non nul et l'envoi D0 réussi sélectionnent la reprise à chaud. Sinon le pilote retire puis resonde son périphérique. [msgbuf.c](https://github.com/gregkh/linux/blob/v6.18.70/drivers/net/wireless/broadcom/brcm80211/brcmfmac/msgbuf.c) attend ctl_completed après émission d'une commande. L'expiration renvoie EIO. La bannière firmware peut donc manquer sur un chemin normal. L'expiration ne distingue pas un problème de firmware, d'interruption ou de transport PCIe.

Sur GEN 7, le paramètre firmware_class pointe vers le binaire générique et deux noms de calibration compressés, identiques au fichier local après décompression. Les compléments CLM et TXCAP sont absents de ce répertoire. Aucun lien causal établi. La carte et son pont sont en D0. Le contrôle de la carte vaut on, runtime actif et D3cold autorisé. Cette permission ne décrit pas l'état atteint pendant la veille. Relever les IRQ, la vitesse, le pilote, le lien et la route avant et après. Comparer les erreurs D3, les échecs de probe et les délais de commandes séparément. Une trace deep distincte contient 16 délais. La campagne de trois cycles en compte 58. Une trace s2idle sans délai ne suffit pas à valider ce mode.

Linux requests D3 acknowledgement, then chooses a hot D0 path or reprobe on wake. A missing firmware banner alone can be normal. An ioctl timeout is evidence of missing command completion. It does not isolate interrupts, firmware, PCI transport or NetworkManager. Both calibration paths match local data. Missing optional blobs have no established causal role. D3cold permission is distinct from observed power state. Compare IRQ deltas, link speed, binding, carrier, route and command errors separately. A distinct deep capture has 16 timeouts, the three-cycle campaign has 58. A single s2idle trace with none is inconclusive.

La [piste Alpine Ridge](S3-FIELD-TEST.md) garde la vérification DMI, le NHI Intel 15d2, le xHCI 15d4 du même pont, le lien d'ordre PM et les contrôles CS_20 avant SXFP. Les deux contrôleurs externes ont été réinitialisés lors d'un essai sans retrait. Le contrôleur interne hébergeant le T1 est distinct. Aucune preuve d'une cause commune avec le Wi-Fi. Isoler SXFP sur un témoin sans SOCW, puis SOCW à SXFP constant. Comparer s2idle séparément, les deux expériences désactivées. Ne pas modifier ASPM, le pays ou la NVRAM en même temps.

Alpine Ridge checks DMI, Intel NHI and sibling xHCI topology, PM ordering and CS_20 readback before SXFP. Two external xHCI controllers reinitialized without removal in one trial. T1 uses a separate internal controller. No shared cause with Wi-Fi has been proven. Compare SXFP alone first, then hold it constant while testing SOCW. Compare s2idle separately with both disabled. Keep ASPM, country and calibration fixed. No automatic reset or power-management override was added.
