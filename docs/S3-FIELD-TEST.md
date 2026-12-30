# S3 · MacBookPro14,3 · Linux 6.18.70

[Résultats et protocole / Results and protocol](GEN8.md) · [Analyse PCIe et Wi-Fi / PCIe and Wi-Fi](HARDWARE.md)

Essais complémentaires. Les simulations PM partielles jusqu’à core ont repris. En vraie S3, le reset USB est visible dans les deux comparaisons PM et kprobes archivées. Désactiver persist a donné une erreur USB -5 puis une réénumération. Après un essai SOCW manuel, le firmware Wi-Fi a été annoncé mais le lien est resté sans porteuse, sans blocage rfkill. Distinguer cette observation de la campagne ci-dessous.

Additional field observations. Partial PM tests through core returned successfully. Both archived PM and kprobe comparisons show a USB reset during real S3. Disabling persist yielded USB error -5 and re-enumeration. One manual SOCW trial saw a Wi-Fi firmware banner but no carrier and no rfkill block. This is separate from the campaign below.

## Français

**Échec de qualification.** Au démarrage, la personne qui teste confirme le fonctionnement de la Touch Bar, des touches, des haut-parleurs et du trackpad. Pilote T1 corrigé, CS8409 standard, garde ACPI active. Le noyau et le pilote T1 correspondent à la candidate, mais l’arbre de modules complet diffère.

Une seule commande de test a abouti à trois cycles deep. Le premier réveil comporte des erreurs PCI D3cold vers D0 et deux contrôleurs xHCI externes qui abandonnent après un seuil annoncé de 65 535 ms chacun. Ces délais peuvent se chevaucher. Un événement de fermeture du capot précède immédiatement la deuxième veille. Après un appui bref sur le bouton d’alimentation, GNOME demande la troisième.

Le pilote T1 signale une reprise aux deux premiers cycles. Aucun message équivalent au troisième. Le firmware BCM43602 annonce sa version aux deux premières reprises. Deux secondes après la troisième sortie, le journal commence à enregistrer 58 expirations de requêtes brcmf_msgbuf_query_dcmd avant redémarrage. Perte du son, de la Touch Bar et du Wi-Fi signalée par la personne qui teste. Aucun nouvel Oops identifié. Après redémarrage, le lien Wi-Fi est actif.

La chronologie ne démontre ni une cause commune ni une régression due au patch T1. Un message de reprise ne prouve pas le fonctionnement physique. Ne pas répéter cette séquence. Avant tout nouvel essai autorisé, isoler les demandes de veille du bureau, observer les transitions PCI et distinguer reprise du firmware et connectivité. Aucun rattachement HID à chaud.

## English

**Qualification failed.** The tester confirmed Touch Bar, keys, speakers and trackpad at boot. Patched T1, standard CS8409 and ACPI guard enabled. Kernel and T1 match the candidate, but the complete module tree differs.

One test command resulted in three deep cycles. The first wake showed PCI D3cold to D0 failures and two external xHCI controllers giving up at a reported 65,535 ms each. Their waits may overlap. A lid-close event immediately preceded the second suspend. GNOME requested the third after a short power-key event.

T1 reported resume and BCM43602 printed its firmware version on the first two wakes only. Two seconds after the third exit, the first of 58 brcmf_msgbuf_query_dcmd timeouts appeared before reboot. The tester reported loss of audio, Touch Bar and Wi-Fi. No new Oops identified. Wi-Fi link was up after reboot.

Neither a shared cause nor a T1 patch regression is established. Resume messages cannot verify physical operation. Do not reproduce this sequence. Before any separately approved trial, isolate desktop suspend requests, observe PCI transitions and distinguish firmware recovery from connectivity. Never rebind HID live.

## Diagnostic hors ligne / Offline diagnosis

Depuis la racine du dépôt, choisir un seul démarrage avec `journalctl --list-boots`. Remplacer `-1` si nécessaire. Cette commande lit le journal du démarrage précédent, sans déclencher de veille. Seuls les compteurs, le mode et les indicateurs sont affichés. Ne jamais publier le journal brut.

From the repository root, select one boot with `journalctl --list-boots`. Replace `-1` if needed. This reads the previous boot without triggering sleep. Only counts, mode and flags are printed. Never publish raw logs.

```bash
journalctl -k -b -1 -o cat --no-pager | nix run path:.#resume-summary
```

| Cycle | Erreurs PCI D3cold / PCI errors | Retraits xHCI distincts / unique removals | Message T1 / T1 resume | Version BCM43602 / firmware banner | Délais Wi-Fi / timeouts |
|---|---:|---:|---|---|---:|
| 1 | 10 | 2 | oui / yes | oui / yes | 0 |
| 2 | 16 | 0 | oui / yes | oui / yes | 0 |
| 3 | 16 | 0 | non / no | non / no | 58 |

Chaque fenêtre va de l’entrée en veille à l’entrée suivante ou à la fin du journal. Les erreurs tardives peuvent avoir une autre cause. Les compteurs PCI comptent les messages. Les retraits xHCI sont dédupliqués par adresse sur les deux bus observés (07 et 7d). Zéro retrait supplémentaire ne prouve pas le retour des contrôleurs. Un indicateur faux signifie que le message manque. Une liste vide avec code 1 indique qu’aucune entrée reconnue n’a été lue.

Each window runs from suspend entry to the next entry or end of input. Late errors may be unrelated. PCI counts refer to messages. xHCI removals are deduplicated by address on the two observed buses (07 and 7d). Zero further removals does not establish recovery. A false flag means the message was absent. An empty list with exit code 1 means no recognized entry was read.

## Thunderbolt et iBridge / Thunderbolt and iBridge

| Cycle | NHI abandon / give-up | tb_cfg_read −108 | tb_cfg_write −108 | xHCI déjà désactivé / already disabled | Reset USB 1-3 | T1 suspension / reprise · suspend / resume |
|---|---:|---:|---:|---:|---|---|
| 1 | 2 | 10 | 2 | 1 | oui / yes | oui / oui · yes / yes |
| 2 | 0 | 10 | 4 | 0 | oui / yes | oui / oui · yes / yes |
| 3 | 0 | 10 | 4 | 0 | oui / yes | non / non · no / no |

Les 40 erreurs Thunderbolt correspondent à ESHUTDOWN. Le résumé compte les messages initiaux, sans recompter les traces. Les deux interfaces hôtes Thunderbolt abandonnent au premier cycle après un délai annoncé de 1 023 ms. Ce délai est distinct des attentes xHCI. Un avertissement PCI signale la désactivation d’un périphérique xHCI déjà désactivé. Les erreurs D3cold concernent les ponts Thunderbolt. Le BCM43602 emprunte un autre port racine PCIe. Ces observations ne démontrent pas la cause du blocage Wi-Fi.

Sur ce démarrage, l’identifiant USB 05ac:8600 associe iBridge au port 1-3. Le résumé suit le port uniquement. Un message de reset ne garantit pas sa réussite. Au troisième cycle, le message de suspension T1 manque lui aussi. L’absence de reprise ne suffit donc pas à incriminer le seul rappel de réveil.

The 40 Thunderbolt errors correspond to ESHUTDOWN. The summary counts the original messages without counting stack traces again. Both Thunderbolt host interfaces gave up on the first cycle after a reported 1,023 ms, separately from the xHCI waits. PCI warned about disabling an already disabled xHCI device. D3cold errors affected Thunderbolt bridges. The BCM43602 uses a different PCIe root port. The cause of the Wi-Fi stall remains unknown.

USB ID 05ac:8600 identified iBridge on port 1-3 during this boot. The summary tracks the port only. A reset message does not establish success. Both T1 suspend and resume messages were absent in cycle three, so the evidence cannot isolate the wake callback.

### Linux 6.18.70

Si le contrôleur est inaccessible, le chemin suivant peut expliquer les avertissements. La valeur interne de going_away n’a pas été mesurée. / This path can explain the warnings if the controller is inaccessible. The internal going_away flag was not measured.

1. [nhi_resume_noirq](https://github.com/gregkh/linux/blob/v6.18.70/drivers/thunderbolt/nhi.c#L1054-L1078) → [tb_domain_resume_noirq](https://github.com/gregkh/linux/blob/v6.18.70/drivers/thunderbolt/domain.c#L553-L566)
2. [tb_ring_start](https://github.com/gregkh/linux/blob/v6.18.70/drivers/thunderbolt/nhi.c#L687-L702) → [__tb_ring_enqueue](https://github.com/gregkh/linux/blob/v6.18.70/drivers/thunderbolt/nhi.c#L326-L339)
3. [tb_cfg_read / tb_cfg_write](https://github.com/gregkh/linux/blob/v6.18.70/drivers/thunderbolt/ctl.c#L1120-L1159) · [pci_disable_device](https://github.com/gregkh/linux/blob/v6.18.70/drivers/pci/pci.c#L2249-L2257)

## Candidate Alpine Ridge SXFP · Linux 6.18

### Français

Le système démarré présente deux domaines Thunderbolt. Chacun possède un pont amont Intel 8086:1578, une interface hôte 8086:15d2 et un xHCI 8086:15d4. Les deux liens racine sont revenus à 8 GT/s ×4 après redémarrage. Chaque interface hôte a un nœud ACPI NHI0. Cela ne prouve ni la présence de la méthode SXFP ni la cause exacte de la perte des liens après S3.

La proposition v4 de Francisco Beltrán Millalén (linux-usb, 2026-11-03) cible ce modèle. Son auteur rapporte des essais sur 6.18.49. Notre adaptation n’a pas été testée physiquement. La [discussion de revue](https://lore-kernel.gnuweeb.org/linux-usb/db829221-b918-4186-9600-d4198c637891%40mailbox.org/T/) signale notamment un risque de concurrence avec xHCI. Le [correctif alternatif de sauvegarde PCI](https://github.com/orospakr/linux-apple-alpine-ridge-suspend/tree/155ffe3a4a963bc8d84df72fa53f14eb16ea9a60) a été étudié séparément. Son module détache un pilote et s’arrête au premier pont. Il n’est pas utilisé.

La variante remplace uniquement le module thunderbolt. Elle crée un lien d’ordonnancement de veille entre le xHCI intégré et son NHI sur le même commutateur, sans adresses de bus fixes. Elle intervient dans le gestionnaire logiciel sous le verrou du domaine, avant arrêt du canal. Le traitement exige un MacBookPro14,3, la topologie prévue, la méthode SXFP, une veille MEM via firmware et la fin de la phase noirq du xHCI. Elle vérifie que le bit 26 de CS_20 est effacé avant SXFP(0). Un échec de lecture, d’écriture ou de vérification empêche l’appel. Le paramètre de protection iBridge SOCW reste inchangé.

**Risques.** Perte possible du réveil par branchement USB-C, de périphériques ou d’affichages externes. Le lien d’ordonnancement agit aussi sur les autres transitions de gestion d’énergie système. Une suspension directe du xHCI peut empêcher l’appel. Le succès de la méthode ACPI ne démontre pas la restauration du lien. Aucune conclusion directe pour le Wi-Fi, le son ou la Touch Bar.

Aucun essai de veille automatique. Après autorisation distincte du démarrage, vérifier d’abord les deux messages « SXFP: xHCI sleep ordering established », le module effectivement chargé, les deux liens et les périphériques usuels. Si l’un des deux messages manque, arrêter la qualification avant la veille. Toute veille nécessite un accord séparé. Ne jamais reproduire les trois cycles, le rattachement HID ou une manipulation de pilote à chaud.

### English

Both Alpine Ridge domains have an Intel 8086:1578 upstream bridge, 8086:15d2 NHI and 8086:15d4 xHCI. Both root links showed 8 GT/s ×4 after reboot. The NHI0 ACPI nodes do not establish that SXFP exists. The v4 proposal linked above reports testing on a MacBookPro14,3 running 6.18.49. This adaptation is untested on hardware. The separate PCI save/restore shim was excluded because it detaches a driver and selects only one bridge.

The experimental thunderbolt module orders each integrated xHCI before its NHI for suspend. The software connection manager runs the workaround under the domain lock while the control channel is available. It requires the exact DMI model and switch topology, firmware MEM sleep, an ordered xHCI through the noirq phase and the ACPI method. It skips SXFP(0) if clearing and verifying CS_20 bit 26 fails. The iBridge SOCW guard stays enabled.

USB-C plug wake, external devices and displays may be lost. Ordering also affects other system PM transitions. Direct completion may skip the workaround. ACPI success cannot establish link recovery or explain Wi-Fi, audio or T1 failures. At an independently approved boot, verify two ordering messages, the loaded driver, both root links and normal peripherals. Stop before suspend if either message is missing. Sleep requires separate approval. Never repeat the three-cycle sequence or rebind HID.

### Vérification hors matériel / Offline checks

Activée dans full, désactivée dans base / Enabled in full, disabled in base: `hardware.macbookpro143.power.alpineRidgeSxfp`. Requiert le profil expérimental 6.18 / Requires the experimental 6.18 profile. Les autres noyaux sont réservés à la compilation / Other kernels are build-only.

```bash
nix build --no-link path:.#thunderbolt-sxfp{,-lts612,-stable73,-latest}
nix build --no-link path:.#checks.x86_64-linux.{sxfp-guards,sxfp-resolution,profile}
```

Le résumé compte les messages par cycle dans `sxfp_completed`, `sxfp_skipped` et `sxfp_failed`. Zéro peut indiquer une condition préalable absente. / These counters count driver messages per cycle. Zero can mean a prerequisite was missing.

## Génération 5 · un cycle S3 / Generation 5 · one S3 cycle

**Qualification partielle.** Sur secteur, capot ouvert, sans périphérique USB-C externe hormis le chargeur, le démarrage était fonctionnel. Au réveil, la personne qui teste signale la perte de la Touch Bar et du son. Environ 20 s perçues, 14,8 s entre les messages noyau d’entrée et de sortie, alarme RTC prévue à 30 s. La sortie précède l’heure programmée. Ces intervalles ne mesurent pas la résidence exacte en S3. Source du réveil indéterminée.

Deux appels SXFP terminés. Aucun message D3cold vers D0, ESHUTDOWN Thunderbolt, retrait xHCI, délai de commande Wi-Fi ou Oops détecté. Les deux xHCI signalent USBSTS 0x401 et une réinitialisation. Les deux liens racine sont revenus à 8 GT/s ×4. Aucun transfert USB externe testé. Le compteur external_xhci_reinitialized compte les contrôleurs distincts annonçant une réinitialisation, indépendamment des retraits.

Le lien Wi-Fi est actif. iBridge a subi un reset USB et le pilote T1 a journalisé la suspension et la reprise. Le gestionnaire appletb est présent. PipeWire sélectionne la sortie analogique interne sans sourdine. La génération 5 utilise le CS8409 standard. Comparer ensuite la récupération GPIO en conservant les mêmes pilotes Thunderbolt et T1, sous réserve d’une autorisation distincte. Aucune manipulation HID à chaud.

**Partial qualification.** On AC with the lid open and only the charger attached, the tester confirmed normal boot operation, then loss of Touch Bar and audio on wake. The tester estimated 20 s. Kernel entry and exit messages were 14.8 s apart, before the scheduled 30 s RTC alarm. These intervals do not measure exact S3 residency. Wake source unknown.

Both SXFP calls completed. No D3cold transition errors, Thunderbolt ESHUTDOWN, xHCI removals, Wi-Fi command timeouts or Oops were detected. Both xHCIs reported USBSTS 0x401 and reinitialization. Both root links returned at 8 GT/s ×4. No external USB transfer was tested. The external_xhci_reinitialized counter tracks distinct controllers reporting reinitialization separately from removals.

Wi-Fi link up. iBridge reset, both T1 sleep messages present and appletb still registered. PipeWire selected the unmuted internal analog sink. Generation 5 used standard CS8409. The next comparison keeps T1 and Thunderbolt unchanged and adds guarded GPIO recovery only, subject to separate approval. No live HID reattach.

## GEN 8 · BCM43602 · Linux 6.18.70

Un cycle deep. Touch Bar et audio fonctionnels au réveil selon le testeur.
Volume très faible aux deux premiers crans au démarrage. Aucun réglage de gain modifié.
Le même réseau a été rejoint sur un autre BSSID après la veille. Cela peut correspondre
à deux radios du même équipement. La fréquence du second n’a pas été mesurée lors de ce premier essai.

One deep cycle. The tester confirmed working audio and Touch Bar after wake.
Very low volume at the first two steps at boot. No gain changes.
The same network was rejoined on a different BSSID, possibly another radio on
the same device. The second frequency was not measured in that first trial.

| Après réveil / after wake | Export avant redémarrage / saved capture | Journal complet / full boot |
|---|---:|---:|
| Déconnexions locales motif 3 / local disconnects reason 3 | 10 | 11 |
| Reconnexions / reconnections | 10 | 10 |
| Statut / status 16 | 22 | 23 |
| WNM Disassociation Imminent | 32 | 38 |
| Réponses BTM refusées par le pilote / driver TX refusals | 32 | 38 |
| brcmf_msgbuf_query_dcmd timeout | 0 | 0 |

Les dix reconnexions prennent 44 à 69 s. La dernière coupure est encore ouverte
à l'arrêt. Chaque alerte précède un refus de 1 à 62 ms. Dans Linux 6.18.70,
brcmf_p2p_send_action_frame (p2p.c) retourne false avant émission pour la
catégorie 10, action 8. cfg80211.c remonte un échec de transmission. Le chemin
brcmf_bss_connect_done peut produire lui-même le statut 16. Ni un refus explicite
du routeur ni la cause des coupures ne sont démontrés. Les 58 délais de commande
de l'ancienne campagne constituent un autre symptôme.

Ten reconnects took 44–69 s. The last outage was still open at shutdown.
Each warning preceded a refusal by 1–62 ms. Linux 6.18.70 rejects the
[BTM response](https://w1.fi/wpa_supplicant/devel/ieee802__11__defs_8h_source.html)
in brcmf_p2p_send_action_frame before transmission. cfg80211.c reports TX
failure and its separate connection completion path can synthesize status 16.
Neither explicit AP rejection nor causation is proven. Earlier command timeouts
are a separate symptom.

### Reproduction locale / local replay

Depuis la racine, un démarrage et une seule interface Wi-Fi par analyse.
Remplacer -1 par 0 pour le démarrage courant. Conserver les journaux bruts hors Git.
La déconnexion préparatoire appartient à la phase précédente. Une absence de
messages peut aussi refléter un journal incomplet.

Run from the root with one boot and one wireless interface per analysis.
Use 0 for the current boot. Keep raw logs private. The pre-sleep disconnect
belongs to the preceding phase. Missing records can also indicate incomplete logs.

```sh
journalctl -b -1 -q -o short-monotonic --no-pager _TRANSPORT=kernel + _SYSTEMD_UNIT=wpa_supplicant.service | python3 qualification/wifi.py
```

### Essai du profil temporaire / Temporary profile trial

Sur batterie, le profil limité au BSSID initial fonctionne avant S3 à 5 500 MHz
(canal 100). Après la sortie noyau, dix événements de statut 16 précèdent la
première connexion. NetworkManager abandonne le profil de test à +79,5 s.
Le profil d’origine se connecte à +82,859 s sur le second BSSID, mesuré cette
fois à 2 412 MHz. Le profil temporaire inactif est supprimé. Aucun verrou
permanent à recommander. La carte est en D0 et les interruptions progressent.

Le journal ne montre aucune nouvelle déconnexion pendant les cinq premières
minutes après association. La série de sondes de la passerelle commence plus
tard, environ 334 s après association. Sur ses cinq premières minutes, 58 réponses
sur 59. L’absence de réponse ICMP isolée ne prouve pas une perte d’association.
Après un balayage, un autre réseau est visible sur le canal 100, mais la radio
initiale est absente des deux caches. Impossible de départager une absence
d’émission de la borne et un défaut de détection par le Mac.

On battery, the temporary profile pinned to the original BSSID worked at
5,500 MHz before S3. Ten status 16 events preceded the first connection after
kernel resume. NetworkManager gave up on the test profile at +79.5 s. The
original profile connected at +82.859 s to the second BSSID, now measured
at 2,412 MHz. The inactive temporary profile was removed. Do not deploy a
permanent lock. The card was in D0 with increasing interrupt counts.

No disconnection was logged in the first five minutes after association.
Gateway monitoring began roughly 334 s after association. Its first five
minutes yielded 58 replies out of 59. A missed probe alone does not establish
a disconnection. A scan found a different network on channel 100, while
the original radio was absent from both caches. This cannot distinguish
an AP transmission issue from a Mac detection issue.

**Prochain contrôle / Next check** — Vérifier simultanément sur un second
appareil si le même réseau émet en 5 GHz. Vérifier la fréquence réelle sur
le Mac avant de chronométrer cinq minutes par bande. Contrôler le lien, les
événements WNM, les déconnexions et la passerelle. Une bascule de bande
invalide le test de la bande de départ. / Check whether another device sees
the same network on 5 GHz at the same time. Verify the actual frequency on
the Mac before timing five minutes per band. Track link, WNM, disconnects
and gateway replies. A band change invalidates the starting band’s trial.

### Suivi tardif du même essai / Late events in the same trial

La première alerte WNM survient 907 s après la connexion en 2,4 GHz.
À +932 et +946 s, deux coupures durent 2,87 et 2,76 s. Les deux reconnexions
utilisent la même radio 2,4 GHz. Cinq alertes, cinq refus TX, aucune expiration
de commande msgbuf sur cet intervalle. Un nouveau balayage après les coupures
retrouve le BSSID initial à 5 500 MHz (canal 100). Son absence du cache était
temporaire. Le moment exact de sa réapparition reste inconnu. Sa visibilité
ne valide ni l’association ni la stabilité après reprise.

The first WNM warning occurred 907 s after connecting on 2.4 GHz.
Two drops at +932 and +946 s lasted 2.87 and 2.76 s. Both reconnects used
the same 2.4 GHz radio. Five warnings, five TX refusals and no msgbuf command
timeouts were observed in this interval. A later scan found the original
5 GHz BSSID again on channel 100. Its earlier absence from the cache was
temporary. Its exact return time is unknown. A five-minute check can miss
these late failures. Visibility alone does not establish a working 5 GHz link.

## BCM43602 · Candidat de laboratoire / Lab candidate

Sur le démarrage précédent, sept déconnexions ont été consignées après S3
jusqu’à la dernière capture privée, y compris la fenêtre d’essai du profil.
Le 5 GHz était redevenu visible mais son activation temporaire n’a pas abouti.
Les 21 refus de transmission sont distincts des 24 statuts 16. Aucune
expiration de commande msgbuf sur cette capture. Ces compteurs ne désignent
pas la cause de toutes les coupures.

The previous boot recorded seven disconnects after S3 through the last
private capture, including the profile trial window. The 5 GHz radio was
visible again but temporary activation failed. The 21 TX refusals are
distinct from the 24 status 16 events. No msgbuf command timeout was
recorded in this capture. These counters do not establish causality.

```sh
nix build --no-link --no-update-lock-file --print-out-paths path:.#brcmfmac-btm-lab
```

Le [patch](../packages/brcmfmac-btm.patch) étend le traitement des trames
sortantes dans brcmf_p2p_send_action_frame du noyau épinglé. Le
[filtre](../packages/mbp143-btm.h) limite le changement aux réponses WNM
de transition BSS (catégorie 10, action 8) sur la station principale
connectée au BSSID de destination, avec contrôle du modèle, de la puce
et du bus PCI. Le chemin de transmission existant garde ses tentatives
bornées et son retour d’état. Le pilote peut interrompre un scan en cours
et attendre une réponse du firmware. Aucun paquet n’est injecté par le test.

La [dérivation](../packages/brcmfmac-btm.nix) applique le patch sans fuzz,
exécute les [tests C](../tests/btm.c) puis vérifie le nom et le vermagic.
Elle produit uniquement `lab/brcmfmac.ko`, hors des profils système et de
l’arborescence de chargement. Aucune installation, aucune modification du
firmware. La transmission effective, la gestion des trames protégées par le
firmware et la stabilité restent à vérifier avant toute adoption. Ne pas
remplacer le pilote actif. Conserver la génération de référence pour le retour.

The [patch](../packages/brcmfmac-btm.patch) extends the pinned kernel’s
outgoing action frame handling. The [guard](../packages/mbp143-btm.h) allows
only WNM BSS transition responses (category 10, action 8) from the connected
primary station to its associated AP on the specified Mac, chip and PCI bus.
It retains the existing bounded retries and TX status handling. This path
can abort a scan and wait for firmware completion. Tests send no frames.

The [build](../packages/brcmfmac-btm.nix) applies the patch with zero fuzz,
runs [C tests](../tests/btm.c) and checks module identity and vermagic.
It emits only `lab/brcmfmac.ko` outside module search paths and system
profiles. No firmware changes. Actual transmission, protected management
frame handling and stability require separate hardware qualification.
Do not replace a live driver. Keep the reference generation for rollback.

### Témoin après redémarrage / Post-reboot control

GEN 8, Linux 6.18.70, pilote d’origine. Cinq minutes sans veille, 61 relevés
sur le BSSID initial à 5 500 MHz, 61 réponses de la passerelle. Aucune
déconnexion, alerte WNM, erreur de statut 16 ou expiration de commande
msgbuf relevée. Le candidat de laboratoire a compilé séparément, sans
chargement. Ce résultat ne valide pas le 5 GHz après S3.

GEN 8, Linux 6.18.70, stock driver. Five minutes without sleep, 61 samples on
the initial 5,500 MHz BSSID and 61 gateway replies. No disconnect, WNM warning,
status 16 failure or msgbuf command timeout observed. The lab candidate built
separately and was never loaded. Post-S3 5 GHz operation remains unverified.

### GEN 9 · BTM · Linux 6.18.70

Échec de reprise stable. Identité ELF du module chargé vérifiée. Un S3
de 3,08 s mesurées, retour automatique signalé. Départ à 5 500 MHz,
association à 2 412 MHz à +4,19 s, passerelle à +5,06 s. Alerte WNM à
+6,27 s, déconnexion motif 12 à +11,82 s, interruption de 42,77 s.
Dix statuts 16, aucun refus TX de la forme précédente, aucun délai msgbuf.
Après reconnexion, plus de cinq minutes sans nouvelle déconnexion journalisée.
La radio initiale reste absente du balayage de contrôle. Test 5 GHz après
veille impossible sur cet essai. Ne pas promouvoir le candidat.

Stable resume failed. Loaded module ELF identity verified. One measured
3.08 s S3 with reported automatic wake. Started at 5,500 MHz, associated at
2,412 MHz after 4.19 s, gateway after 5.06 s. WNM warning at +6.27 s,
reason 12 disconnect at +11.82 s, outage lasting 42.77 s. Ten status 16
events, no previous-style TX rejection or msgbuf timeout. No further logged
disconnect for over five minutes after reconnection. Original radio absent
from the follow-up scan. Post-sleep 5 GHz could not be tested. The missing
error message does not establish successful delivery. Keep experimental.

## GEN 10 · BCM43602 · 5 GHz

### Diagnostic GEN 9 / GEN 9 diagnosis

La capture privée du premier cycle s’arrêtait avant deux autres veilles.
Le journal complet du même démarrage montre les résultats suivants.
Le [motif 12](https://github.com/wireshark/wireshark/blob/master/epan/dissectors/packet-ieee80211.c)
signale une désassociation liée à la gestion de transition BSS. Il ne prouve
ni la réception de la réponse par la borne, ni la cause de la perte du 5 GHz.

The full journal extends the first private capture by two more cycles.
Reason 12 identifies a BSS transition disassociation. It does not prove that
the AP received a response or explain why 5 GHz disappeared.

| S3 | Journal de préinitialisation BCM43602 / preinit message | Motif 12 / reason 12 | Délais msgbuf / timeouts | Association / connection |
|---|---:|---:|---:|---|
| 1 | 1 | 1 | 0 | 2,4 GHz puis perte 42,77 s / then 42.77 s outage |
| 2 | 1 | 0 | 0 | même BSSID / same BSSID |
| 3 | 0 | 0 | 42 | aucune / none |

Le troisième cycle est compatible avec un échec du chemin de reprise à chaud
dans `brcmf_pcie_pm_leave_D3`. Aucun marqueur ne prouve la branche exécutée.
Les changements de radio sont aussi observés sur des démarrages sans veille.
La présence en D0 après le réveil ne mesure pas l’alimentation pendant S3.

Cycle three is consistent with hot resume failure, but the executed branch
was not traced. Radio changes also occur on boots without suspension.
D0 after wake cannot establish power state during S3.

### Candidat / Candidate

La [proposition Omarchy 5619](https://github.com/omacom/omarchy-pkgs/pull/5619)
(révision `84600fafabde00bf60c0427f2109ecdaa670a4eb`) décrit la perte du réglage
du frontal radio après une réinitialisation. Notre [adaptation](../packages/mbp143-fem.h)
limite le bit 4 de ChipCommon aux MacBookPro14,3, BCM43602 PCI 14e4:43ba,
sous-système Apple 106b:0173. Avant chargement du firmware, elle vérifie la
fenêtre PCI, refuse une lecture invalide, préserve les autres bits et vérifie
l’écriture. Elle conserve le traitement BTM GEN 9. Aucun reset ajouté, aucune
modification du fichier de firmware ou de la NVRAM. Le reset de la proposition
vise le 14,2. La [variante D0](https://github.com/omacom/omarchy-pkgs/pull/596)
a été essayée en s2idle et reste exclue de ce test S3.

The candidate retains GEN 9 BTM handling. It checks the exact model, PCI and
subsystem IDs, validates the PCI window, skips invalid reads and sets only
the discrete front-end selection bit if missing before firmware download.
It verifies readback. No new reset or firmware/NVRAM file change. The linked
reset proposal targets a different model. The D0 proposal has s2idle evidence
and is not part of this S3 test. This patch cannot repair a stalled bus when
firmware download never runs.

Depuis GEN 9, sans activation / From GEN 9, without activation:

```sh
host=$(bash qualification/prepare-btm.sh /etc/nixos fem) || exit 1
nix build --no-update-lock-file --out-link "$host.system" \
  "path:$host#nixosConfigurations.macbookpro143.config.system.build.toplevel"
bash qualification/verify-btm.sh "$host.system" fem
nix store diff-closures /run/booted-system "$host.system"
```

Qualification physique en attente. Après autorisation, vérifier l’identité du
module, le marqueur `mbp143-fem` au démarrage puis après un seul S3 surveillé.
Mesurer cinq minutes par bande, passerelle et journal, sans forcer une bascule
si le lien est instable. Arrêter au premier échec. Conserver GEN 9 et GEN 8.
Le compteur `firmware_loads` compte les messages de préinitialisation,
y compris ceux précédant la sortie du noyau. Zéro peut indiquer une reprise
à chaud ou une capture incomplète.

Hardware pending. After approval check the loaded build ID and the
`mbp143-fem` marker at boot and after one supervised S3. Check gateway and
logs for five minutes per band. Stop at first failure, keep GEN 9 and GEN 8
for rollback. The firmware counter counts preinit messages, including those
before suspend exit. Zero may reflect hot resume or incomplete evidence.

### GEN 10 · Premier cycle sur batterie / First battery cycle

Linux 6.18.70, identité ELF vérifiée. FEM déjà actif au démarrage, restauré
au réveil. Avant S3, 61/61 réponses en 2,4 GHz (médiane −90 dBm), puis
61/61 à 5 500 MHz (−51 dBm) après rapprochement et transition spontanée.
Veille de 3,41 s. Même BSSID 5 GHz à +4,22 s, passerelle à +5,04 s,
35/35 réponses jusqu’à environ +176 s. Aucune déconnexion, alerte WNM,
expiration msgbuf, erreur de statut 16, WARN ou Oops. Une perte GPIO et
un reset USB. Présence HID et audio, fonctionnement physique à confirmer.
Restent le 2,4 GHz après veille, la durée de veille et le troisième cycle.
Limiter chaque prochaine mesure à trois minutes.

Linux 6.18.70, loaded build ID verified. FEM already set at boot and restored
on wake. Before S3, 61/61 replies at 2.4 GHz (median −90 dBm), then 61/61
at 5,500 MHz (−51 dBm) after moving closer and roaming automatically.
Sleep lasted 3.41 s. Same 5 GHz BSSID at +4.22 s, gateway at +5.04 s,
35/35 replies through approximately +176 s. No disconnect, WNM warning,
msgbuf timeout, status 16, WARN or Oops. One GPIO loss and one USB reset.
HID and audio present, physical checks pending. Remaining checks include 2.4 GHz resume,
longer sleep and cycle three. Limit subsequent measurements to three minutes.

GEN 10, cycles 2 et 3 sur 5 500 MHz. Veilles de 2,87 et 4,07 s, association
en 4,19 et 4,25 s, passerelle à +5,04 s dans les deux cas. Chaque cycle
compte 22/22 réponses, une restauration FEM, aucun délai msgbuf ni déconnexion.
Le blocage du troisième réveil GEN 9 ne s’est pas reproduit dans cette série
courte. Une perte GPIO et un reset USB par cycle.

GEN 10, cycles 2 and 3 at 5,500 MHz. Sleeps lasted 2.87 and 4.07 s, association
took 4.19 and 4.25 s, gateway reachable after 5.04 s both times. Each cycle
had 22/22 replies, one FEM restoration, no msgbuf timeout or disconnect.
The GEN 9 third-wake stall did not recur in this short run. One GPIO loss
and one USB reset per cycle.

GEN 10, cycle 4 avec profil temporaire fixé à 2 412 MHz. Veille de 2,97 s,
FEM restauré, même radio à +4,06 s. Trois sondes sans réponse pendant la
reconnexion, puis 24/24 réponses de +6,16 à +53,90 s. Aucune déconnexion,
erreur de statut 16, alerte WNM ou expiration msgbuf pendant la mesure.
Profil temporaire supprimé, profil initial à 5 500 MHz avec passerelle joignable.
Un seul cycle court sur cette bande, sans validation de longue durée.

GEN 10, cycle 4 pinned to 2,412 MHz for the trial. Sleep lasted 2.97 s.
FEM restored, same radio at +4.06 s. Three unanswered probes during recovery,
then 24/24 replies from +6.16 to +53.90 s. No disconnect, status 16, WNM alert
or msgbuf timeout during measurement. Temporary profile removed. Original
profile restored at 5,500 MHz with gateway reachable. One short cycle on
this band does not establish long-term stability.
