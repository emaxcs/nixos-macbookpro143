# GEN 31 - BCM43602 VHT80

**Démarrage confirmé** - [Résultats et mode opératoire](BCM43602-VHT80.md#gen31).
Les deux NVRAM installées indiquent FR/258. Canal 100/80, centre 5530 MHz,
FR DFS-ETSI. Mesure manuelle 385/236 Mbit/s, pointe à 430 en réception.
Lecture directe après démarrage confirmée FR/258, 84 entrées dont 16 à
80 MHz, 4 au centre 106, chanspec 0xe06a, PHY 650/650. Aucun essai S3.
Option de première installation `--fr-regrev` désactivée par défaut.
144 tests Python et contrôles Nix du bootstrap, profil, fichiers Wi-Fi,
scripts et D11AC réussis. Matrice de construction locale réussie sur
6.12.123, 6.18.70, 7.3.10 et 7.4. Validation matérielle sur 6.18.70 seulement.

# GEN 30 - BCM43602 VHT80 - 31 décembre 2026

**Essai NVRAM seul après `4a2e9ed`** - La sauvegarde contient 00/245.
La seule différence locale est le passage à FR/245. Les deux fichiers
installés concordent. La reconstruction témoin reproduit exactement la
GEN 30. La copie privée avec `regrev=258` a été construite hors ligne.
Même noyau, modules, paramètres, logiciels et binaire Wi-Fi. Les deux
copies décompressées diffèrent du témoin uniquement par cette ligne.
Contrôle préalable sans privilèges réussi. Installation, vérification
EFI privilégiée et démarrage à confirmer. Lire `mbp143-vht80` **avant**
toute commande de changement de profil. Voir [interprétation](BCM43602-VHT80.md#nvram-test).
Le système actif et la configuration de référence ont été laissés intacts.

**Mode manuel de `8f2c714` testé en 5 GHz** - Les cinq candidats tiennent
100/80, centre 106, pendant les relevés. Cinq restaurations FR/0 par Ctrl+C
confirmées. [Speedtests manuels](BCM43602-VHT80.md#live) en Mbit/s,
FR/0 211/201, FR/258 430/263 et FR/5 364/279. Moyenne du téléphone
429,5/386 sur le même canal primaire. Priorité à FR/258 pour répéter les
mesures et à FR/5 pour comparer l’émission. Aucun changement de production.
Entrée, expiration des cinq minutes et mode manuel 2,4 GHz restent à
confirmer sur la machine. Puissance, DFS, répétabilité et S3 restent ouverts.

**Résultat matériel de `07fa3b3`** - [Campagne en connexion](BCM43602-VHT80.md#live)
terminée. FR/2, 5, 258, 514 et 770 en 100/80, centre 106, concordance
`0xe06a` et `iw`. Toutes les liaisons 2,4 GHz en 1/20. 12/12 liaisons,
11/12 paires HTTPS, expiration du téléchargement 5 GHz FR/770. Les six
passages MPC 0x4 vers 0x0 ont réussi. Retour FR/0 en 100/40 et reconnexion
automatique confirmés. Aucune modification persistante. À suivre, isoler le
débit local avec un serveur Ethernet, vérifier la répétabilité, la puissance
et le comportement radar avant de choisir une révision. S3 séparé.

**Après l’essai réel de `ccd2ec2`** - Le passage entre les deux bandes FR/0
fonctionne. HTTPS descendant/montant 170,91/79,83 Mbit/s sur 100/40 et
31,10/26,06 sur 1/20. Interruption avant la première association FR/2.
Table FR/0 restaurée, reprise réseau manquée, redémarrage en GEN 30 confirmé.
Deux déconnexions locales (motif 3), sans reconnexion après la seconde.
L’ancien contrôle mélangeait masque radio et pays. La première erreur a été
masquée. MPC reste à confirmer par la nouvelle trace. La variante de reprise
vérifie séparément le blocage logiciel, le pays et la prise en charge par
NetworkManager. 134 tests Python réussis. Prochaine commande en conditions
RF contrôlées, `mbp143-vht80-live --resume-lab-speed` depuis le terminal du
Mac. Cinq candidats à mesurer, puis FR/0, sur 5 et 2,4 GHz. Aucun candidat
validé en connexion à ce stade. Voir [protocole](BCM43602-VHT80.md#live).

**Reprise après redémarrage** - Génération 30 démarrée et vérifiée contre le
profil système. Linux 6.18.70, canal 100/40, centre 5510 MHz, -53 dBm et
300/300 Mbit/s PHY. Le précontrôle NetworkManager identifie les deux bandes
à 2412 et 5500 MHz. Le paquet de `ea74c4c` et les contrôles Nix scripts et
D11AC ont été reconstruits ou vérifiés. Le script révisé conserve le bilan
partiel, distingue les liens des débits et répartit les mesures dans le temps.
Prochaine étape en conditions RF contrôlées, `--lab-both-speed` au terminal
local. Aucun profil expérimental n’a encore été qualifié en liaison réelle.

**Puissance, GEN 30** - FR/0 connecté à 40 MHz sur 100, -59 dBm, RX/TX
PHY 240/243 Mbit/s. Table de puissance refusée (-52), cible non vérifiable
par le premier lecteur. Lecteur GET_VAR mis à jour en `aef07f4`. Comparateur
`--targets-offline` du commit `bfda339` exécuté sur la machine. En connexion
avant et après, version 0, canal 0xd866, trois chaînes et au moins un octet
hors plage. Échec de commande hors connexion avant la fin du contrôle FR/0.
**0/5 candidats testés pour la puissance**, retour et reconnexion FR/0 confirmés.
Le code -52 précédent concernait une autre commande. Le nouveau comparateur
identifie les opérations, les chaînes et le nombre de paires complètes.
Avec `9a4dea3`, les trois chaînes donnent -128 en connexion et GET
`txpwr_target_max` échoue avec -52 dès la déconnexion, avant même le
blocage radio, puis encore à 100/40 radio bloquée. Ne pas répéter.
La puissance rayonnée et le traitement réel d’un radar restent inconnus.

**Liaison** - Précontrôle réel, 5500 et 2412 MHz sur le même réseau.
Premier contrôle FR/0 sur 100/40, 147,99 / 48,66 Mbit/s HTTPS.
La bascule 2,4 GHz n’a pas confirmé le point d’accès. Retour FR/0 confirmé.
Nouvelle variante `vht80-live` avec copies temporaires des profils, bande et
point d’accès fixés, 123 tests Python. La campagne sur cinq révisions
reste expérimentale et sans résultat physique. Voir [protocole](BCM43602-VHT80.md#live).

**DFS mesuré, GEN 30** - Le testeur a lancé `--dfs-offline` du commit
`6594129`. FR/0, 2, 5, 258, 514 et 770 ont donné les mêmes 114 lectures
sur les 19 canaux HT20 (quatre hors DFS à 0x07, quinze à 0x2f).
Recouvrement public macOS en zone DFS, 15/15 et 14/14 à 20 et 40 MHz,
0/12 à 80 MHz sur FR/0, 12/12 sur chacun des cinq candidats. Aucun
profil expérimental utilisé en connexion. Retour et reconnexion FR/0
confirmés à 40 MHz sur 100. Ne pas répéter ces lectures pour ce firmware.

**DFS inventory complete** - Six matching flag sets on 19 primaries.
All five trials cover the twelve public Apple VHT80 entries on DFS
primaries, including 100. Actual radar handling and power limits remain
unverified. Reconnected on FR/0 at 40 MHz.

**Matrice terminée sur 106b:0173** - Le testeur a exécuté le comparateur
`7f833b5` sur la GEN 30 après l’essai FR/3 de `8e66686`. 18 tables lues sur
21 valeurs, trois groupes et trois erreurs -52 (4, 245, 260). FR/2, 5, 258,
514 et 770 offrent les quatre primaires du centre 106 en 80 MHz avec 18
configurations HT40 en 2,4 GHz. Les autres profils VHT80 n’offrent que
20 MHz en 2,4 GHz. Retour à FR/0 et reconnexion confirmés. Ne pas répéter
la matrice pour cette version du firmware. Aucun profil expérimental déployé.

**Suite** - Pour 106b:0173 et le firmware 7.35.177.61, obtenir la correspondance
FR du constructeur et les limites RF avant un test en émission. Vérifier
ensuite l’association réelle à 5530 MHz de centre, les débits, la stabilité
et les deux bandes. Un démarrage de diagnostic séparé permettrait de localiser
la sélection initiale de FR/0. Aucun changement de génération ni push.

**Hardware matrix complete** - 18 inventories and three SET errors on the
reference board. Five revisions expose 80 MHz on primary 100 and retain
2.4 GHz HT40 entries. FR/0 was restored and reconnection succeeded. Board
mapping, power, radar behavior, actual 80 MHz association and throughput
remain open. No automatic selection or publication.

Branche locale `fix/bcm43602-vht80`, base `e8da333`. [Mesures, sources, tests et retour arrière / evidence and rollback](BCM43602-VHT80.md).
Le testeur confirme une reprise après veille prolongée capot fermé avec son, Touch Bar et Wi-Fi. Durée et mode non instrumentés pour cet essai. La largeur reste à 40 MHz. Le lecteur GET_VAR confirme FR/0 et zéro VHT80. Le système de diagnostic 6.18.70 a été construit et sa résolution vérifiée, sans démarrage. GEN 30 reste active. Aucun changement de pays, de calibration ou de puissance.
Prochaine étape, obtenir les paramètres Apple/Broadcom pour 106b:0173 et comparer les mesures de la même carte. Ne pas déployer les valeurs d’un autre modèle. Aucun push avant validation.

Long closed-lid sleep followed by working audio, Touch Bar and Wi-Fi was reported once. Mode and duration were not measured. GEN 30 remains active at 40 MHz. Firmware FR/0 confirmed. Diagnostic candidate built and checked for module selection, never booted. Await board-specific RF evidence.

## Retour de macOS - comparaison avant veille

MacBookPro14,3, BCM43602/2 confirmée, 106b:0173. macOS 26.7.3 associé à 80 MHz sur le canal 100, lecture privée refusée. GEN 30 redémarrée, même point d’accès à 80 MHz, liaison à 40 MHz. FR/0 confirmé avant S3, les 68 entrées correspondent aux deux anciennes captures. Les masques cfg80211 sont instrumentés dans le candidat uniquement. Avant toute activation, conserver GEN 30 et obtenir un accord. La table RF de la carte reste à établir.

Same board, same channel. macOS reached 80 MHz, Linux firmware exposed zero 80 MHz entries before suspend. The optional channel-flag trace needs a separate approved boot. The installed system performs no automatic revision selection.

## Historique Touch ID T1 - 30 décembre 2026

## État de main / Current status

Le profil complet reprend les réglages testés jusqu’à GEN 25. Le premier sudo après redémarrage a été jugé satisfaisant avec préchargement. Un démarrage ponctuel via BootNext a chargé systemd-boot. L’automatisation EFI reste facultative. Les sections suivantes sont des notes historiques, pas des instructions d’installation.

Full includes the settings tested through GEN 25. First sudo with warmup and one BootNext launch of systemd-boot were confirmed by the tester. EFI scheduling remains opt-in. The following entries are historical. See [installation](../README.en.md), [Touch ID](TOUCH-ID.md#gnome-touch-id) and [boot](BOOT-NEXT.md).

À qualifier / Pending: installation neuve / fresh install, S3 sur secteur / AC wake, Touch Bar après veille longue sur batterie / long battery sleep, Bluetooth and Thunderbolt.

## Historique - GEN 24 et préparation de GEN 25

Touch Bar au démarrage et comportement général confirmés. Première utilisation sudo plus lente. Deux démarrages montrent un échec du relais puis une relance, environ 5,26 s de xART à fprintd. Option warmup préparée sur la branche et activée uniquement dans la candidate. Construction hors ligne, quatre contrôles Nix, verify-system et check-gdm réussis. PAM, noyau, modules et initrd inchangés. Aucun déploiement. Mesurer le premier sudo avant toute autre action biométrique et comparer au deuxième. Voir TOUCH-ID.md.

## Candidate GEN 24 révisée - Touch Bar dès GDM

GEN 23 toujours active. Le journal de gdm-greeter confirme le refus ConditionGroup=t1bridge. Le même rendu normal est désormais demandé dans GDM et la session, avec F1-F12 uniquement pendant Fn. Marge droite expérimentale de 24 pixels, boutons audio visibles avant disponibilité de la sortie. Premier essai de test F3 hors géométrie, corrigé sur la surface 130x20. Après interruption sur batterie, compilation reprise sur secteur. 401 + 96 tests Rust et 61 tests Python réussis. Construction NixOS hors ligne réussie, verify-system.sh et check-gdm.sh en mode unlock réussis. Noyau, modules et PAM identiques à GEN 23. Seul changement de groupe, gdm-greeter rejoint t1bridge. Gestionnaire 0.3.3, Seahorse standard. Aucun déploiement. À vérifier physiquement avant et après connexion selon TOUCH-ID.md.

## GEN 24 révisée - interface seule

Abandon de la candidate de connexion initiale par empreinte. Conserver la politique GEN 23 et le gestionnaire 0.3.3. Mot de passe à la connexion, choix entre mot de passe et Touch ID au déverrouillage. Reprise après veille encore à qualifier.

## Profil complet et installation neuve

Sur cette branche, --full et nixosModules.default reprennent Touch ID GEN 23. Le profil minimal passe à nixosModules.base. Sélection automatique du seul compte normal, choix explicite si plusieurs. Inscription volontaire GNOME ou Bash dans TOUCH-ID.md. Évaluation du système complet sur cible fictive réussie après correction du double import du test. Aucun changement de la machine active. Installation physique à qualifier.

## GEN 23 démarrée — déverrouillage GNOME

Option pam.screenLock désactivée par défaut. Construction hors ligne réussie, contrôles touchid-guards, touchid-pam-failure et scripts satisfaits. check-gdm.sh vérifié sur GEN 22 et la candidate. Seul ajout PAM gdm-fingerprint. Noyau, modules et initrd inchangés. Sur le MacBookPro14,3, la personne ayant testé Super+L confirme le déverrouillage par mot de passe et par empreinte avec invite en français. Refus et secours par mot de passe confirmés. Trois tentatives observées sous GNOME, un essai par appel PAM. Nouveau profil --gnome-touchid testé sur cible synthétique. Restent une installation physique, l’expiration avec secours par mot de passe, un compte sans empreinte et la reprise S3. Ensuite reprendre la perte de Touch Bar après veille longue sur batterie et le réveil spontané sur secteur.

## GEN 22 — essais physiques réussis

Invites GNOME et Polkit en français et vérification sudo différée confirmées. Consigne de 7 s environ, délai configuré à 10 s, expiration exacte non mesurée. Connexion et déverrouillage GNOME au mot de passe.

## Après GEN 21 — délai et langue Polkit

Invite sudo générique française observée. Message GNOME encore anglais. Candidate hors ligne avec délai de 10 s, traduction de pkexec et locale du thread PAM polkit-1. 61 tests et secours Unix isolé réussis. Politique identique hors deux traductions, noyau, initrd, modules et GDM inchangés. Vérification graphique réelle en attente.

## GEN 20 — invites génériques FR et EN

Utilisateur satisfait des essais sudo et Polkit. Candidate compilée, non activée. GTK sous Xvfb en deux langues, neuf configurations de langue comparées avec Rust, 401 tests Rust et 61 tests Python réussis. Traductions du module PAM et secours vérifiés hors ligne. À confirmer dans une fenêtre GNOME réelle.

## GEN 20 — deux variantes hors ligne

Options sudo et polkit-1 indépendantes. Variante combinée compilée, 61 tests réussis, piles auth identiques pour les deux services, autres fichiers PAM et noyau inchangés. GDM et verrouillage au mot de passe. Polkit couvre aussi les demandes de gestion des empreintes. Aucune activation ni validation privilégiée réelle. Retour possible sur GEN 19.

## sudo — candidate hors ligne, aucune activation

GEN 19 reste active. Seul sudo diffère dans PAM. GDM reste au mot de passe. 61 tests, contrôles Nix, six pannes isolées et trois essais de mot de passe jetable réussis. Test physique privé réussi (0 et 11). Après injection du refus 11 en bac à sable, mot de passe correct accepté, incorrect et vide refusés. sudo réel non testé. Autorisation distincte avant installation.

## GEN 19 — gestionnaire GTK 0.2.0 sous GNOME

Deuxième inscription et progression confirmées par utilisateur, doigt attendu reconnu et autre doigt refusé. Deux empreintes recensées par fprintd. Suppression individuelle réussie. Seule l’empreinte attendue reste inscrite et sa vérification physique a réussi.

## GEN 19 — déverrouillage manuel validé hors veille

Mot de passe actif et empreinte désactivée dans les profils GDM et session. Verrouillage puis déverrouillage par mot de passe confirmés par utilisateur. Un cycle S3 confirmé, environ 45 s, SOCW pre et post terminés, aucune erreur gdm-fingerprint. Essai déclaré concluant. Essai intégralement sur batterie selon utilisateur. Le relevé ADP1=1 ultérieur ne date pas un branchement. Origine du réveil non précisée.

## GEN 18 — Touch Bar revenue, déverrouillage GNOME bloqué

Sur secteur réveil automatique, barre et Touch ID confirmés. Sur batterie réveil manuel après environ 30 s, barre visible, saisie du mot de passe indisponible. Redémarrage effectué par utilisateur. Trois paires SOCW complètes dans le journal précédent, quatrième entrée sans sortie observée. 29 erreurs gdm-fingerprint absent. Candidate avec politique dconf vérifiée hors ligne, noyau, initrd, modules et PAM identiques. Tester le verrouillage sans veille en premier.

## GEN 17 — trois cycles S3 sur trois démarrages, écran noir signalé

Deux reprises avant tout démarrage de fprintd. PAM inchangé. Candidate experimentalSocw compilée hors ligne, noyau et quatre pilotes T1 identiques, deux hooks vérifiés, 61 tests réussis. Aucun appel firmware ni installation. Risque de gel, accord explicite avant essai. Voir docs/TOUCH-ID.md.

## GEN 17 — avant le premier S3

Pilote corrigé chargé, build ID confirmé. Affichage, tactile, volume, luminosité et reconnaissance de l’index confirmés au démarrage. Sur batterie, deep sélectionné, compteur de suspensions réussies à zéro. Capture privée gen17-before.json. Reprise à qualifier.

## Candidate wakeDisplay — 29 décembre 2026

Deux acquittements USB, tampon non noir, panneau noir. PR 47 adaptée, option désactivée par défaut. Candidate basée sur GEN 16 avec autoApproveExisting et gestionnaire 0.2.0. Tests C, compilation 6.18.70, comparaison PAM et sélection du pilote réussis. Aucun SOCW. Démarrage, S3 et vérification physique en attente.

## Écran Touch Bar toujours noir après relance des deux services

Relances confirmées, DRM connecté et actif, NCM présent. Aucun échec USB du protocole affiché. Trois points dynamic_debug disponibles. qualification/touchbar-frames.sh --check, --self-test et ShellCheck réussis. --trace à exécuter depuis la session graphique sans préfixer le script par sudo. Un accusé de réception ne prouve pas un affichage visible.

## GEN 16 — veille pendant inscription

fprintd a signalé « Cannot run while suspended ». Une empreinte listée après S3. T1 NCM et DRM présents, sortie active, écran noir confirmé malgré relance du rendu utilisateur. Relance du service matériel demandée, résultat à confirmer. Gestionnaire 0.2.0 compilé, français et liste vérifiés sur la machine, étapes et annulation testées sous Xvfb. Inscription réelle à qualifier.

Contrôles réussis, 60 tests Python, ShellCheck, génération candidate avec gestionnaire et politique enrollmentUser, comparaison PAM et modules. Lecture D-Bus réelle sur GEN 16 réussie sans scan. Candidate non installée.

## Gestionnaire GTK — 29 décembre 2026

GEN 16 toujours démarrée. Fenêtre testée sous Xvfb hors bus. Contrôles de sélection et annulation validés sur états synthétiques. Onglet PAM en lecture et brouillon JSON uniquement. À tester sur GNOME puis Plasma avec lecteur réel sans supprimer la dernière empreinte.

## Candidat après GEN 16 — premier enrôlement

Option enrollmentUser compilée hors ligne. Contrôles touchid-guards, touchid-pam-failure, verify-system et deux séries pam_unix isolées réussis après ajout du helper unix_chkpwd au bac à sable. PAM actif inchangé. Tester le doigt existant puis un deuxième avec consentement. Ne pas effacer le premier pour simuler une installation vierge.

## PAM isolé — deux pannes testées

Contrôles Nix touchid-pam-failure et touchid-guards réussis. Bus indisponible et bus sans fprintd, module suivant atteint puis refus. Témoin et chemins D-Bus corrigés pendant les essais. Aucun changement actif. Restent le vrai secours par mot de passe, la panne du relais en cours de demande et la qualification de chaque consommateur.

## GEN 16 — autorisation automatique confirmée sur un démarrage

Sans sudo, verify-match puis verify-no-match. Unité mbp143-t1-approve active, résultat success, marqueur root 0600. PAM identique à GEN 15. Avant toute intégration PAM, vérifier les garanties du relais et le comportement en panne. Veille et arrêt complet restent à qualifier.

## GEN 15 — premier essai après redémarrage réussi

Après autorisation temporaire, verify-match sans réenrôlement. Texte français et logo confirmés. Le relais a échoué puis redémarré avant fprintd. La cause reste ouverte. Doigt non enregistré refusé au contrôle suivant. Option autoApproveExisting préparée hors système actif, à qualifier au prochain démarrage autorisé.

## Persistance GEN 14 confirmée au second essai

Après redémarrage, verify-unknown-error avant récupération du relais puis verify-match sans réenrôlement. Candidate suivante avec attente bornée et cinq libellés français compilés. Vérifier le tout premier essai après démarrage et le rendu sur la barre. PAM inchangé.

## GEN 14 — vérification physique

Un verify-match et un verify-no-match confirmés sur le même démarrage. Procédure après redémarrage volontaire, rétablir le marqueur temporaire /run/t1-lab-approved puis démarrer fprintd. Vérifier sans réenrôler. PAM reste désactivé. Après livraison Touch ID, reprendre la perte de Touch Bar après longue veille sur batterie.

## GEN 14 — premier enrôlement physique réussi

Premier essai en échec pendant la préparation du trousseau. Après activation temporaire des diagnostics et redémarrage du courtier, quatre étapes réussies puis enroll-completed. Journal du courtier, phase enroll réussie. Relais et xART actifs. Cause du premier échec non établie. Ne pas réenrôler ni supprimer la calibration.

## GEN 14 démarrée — calibration automatique réussie

Profil 14 confirmé. Lien privé prêt, import exécuté avec code 0 et contrôle du fichier non vide réussi. Aucun contenu lu par le diagnostic. Services Touch Bar actifs. Marqueur absent, fprintd inactif. Prochaine étape, essai supervisé après accord explicite. PAM inchangé.

## Import de calibration — suivi

Échec manuel sur GEN 13 sans détail. Le lien t1ncm0 était inactif et la règle de sortie bloquait le TCP 52032 requis par LiveBridgeConnection. La nouvelle candidate lance la préparation NCM puis l’import après 20 secondes, en limitant le trafic à la T1. Erreurs expurgées. Vérifier le résultat du service mbp143-t1-calibration après démarrage. Aucun enrôlement automatique.

## GEN 13 démarrée
Validation physique GEN 13 : son de progression entendu sur les boutons volume avec le fournisseur GTK3 c3d0f89 via une surcharge temporaire du service utilisateur. Correctif intégré aux sources Nix. GEN 13 installée ne le conserve pas au redémarrage.
Retour humain suivant : jauges son et luminosité visibles. Son de progression absent uniquement depuis la Touch Bar. Dépendance GTK3 corrigée, lecture directe réussie côté commande, essai du service utilisateur en attente.

USB 2 et contrôles NCM confirmés. Table t1lab communiquée, extension GNOME active, boutons volume revenus selon le test humain. Jauges et son de retour absents lors du premier essai. Appel D-Bus direct accepté. Fournisseur corrigé construit, non activé. PAM inchangé. Aucun import ni enrôlement.

## GEN 13 installée pour le prochain démarrage

Profil 13 confirmé après la commande boot de l’utilisateur. GEN 12 encore active, profils 11 et 12 présents, 94 Mio libres sur EFI. Vérification hors ligne des modules, unités et fichiers PAM réussie. Aucun marqueur biométrique créé. Après redémarrage, confirmer GEN 13, tester les commandes GNOME et vérifier le réseau privé et le pare-feu avant tout import ou enrôlement autorisé.

## GEN 12 démarrée, candidate biométrique construite

Priorité Touch ID. **Après livraison de Touch ID, rappeler à l’utilisateur
de reprendre la perte de la Touch Bar après une longue veille sur batterie
sans chargeur.** Ne pas lancer cette investigation avant. Problème distinct
du réveil spontané sur secteur. Ne jamais réassocier iBridge à chaud.

* GEN 12 active, USB 2, t1_cfgsel, appletbdrm et apple_t1_ncm chargés,
  contrôle t1ncm0 réussi, interface non gérée et sans route IPv6. Services
  matériel et utilisateur actifs sans redémarrage. fprintd absent comme prévu.
* Retour humain, tactile et autres commandes opérationnels, boutons volume
  manquants et indicateurs GNOME son et luminosité absents. Aucune variable
  T1BRIDGE_DESKTOP_PROVIDER dans le service utilisateur. Voir le guide.
* Candidate issue de 5ee1894, vérifiée hors ligne, aucun démarrage à ce
  stade. Le fournisseur lit PipeWire en 31 à 33 ms. Quatre nouveaux tests
  dans 22df239. Fichiers PAM, quatre pilotes T1, audio, Wi-Fi et Thunderbolt
  identiques à GEN 12. Limite de trois entrées, secours GEN 12 et GEN 11.
* Après accord et démarrage, contrôler la génération, les services, les
  touches et le lien privé, puis le pare-feu effectif avant tout essai
  biométrique. Confirmer l’autorisation pour importer la calibration locale
  et pour enrôler. FDRData présent sans inspection. Aucun marqueur créé.
  En cas d’échec revenir à GEN 12, ou GEN 11 pour les touches HID.

## GEN 12 préparée pour le prochain démarrage

L’utilisateur a confirmé FDRData présent sans inspection du contenu et les fichiers de démarrage GEN 10 et 11. Installation réussie par nixos-rebuild boot --store-path de la variante display du commit 306cc4b. Profil système 12 vérifié, GEN 11 encore en cours, profils 7 et 11 préservés, 132 Mio disponibles sur EFI. PAM inchangé.

Après redémarrage, vérifier /run/booted-system, python3 touchid/probe.py, les services t1-touchbar-hw et t1-touchbar utilisateur, Fn, webcam et Wi-Fi. Aucun import ni enrôlement. Secours GEN 11. Ne jamais réassocier iBridge à chaud.

## Historique avant installation

Branche locale `feat/apple-t1-touchid` depuis `af4cdf8`. Voir le
[guide et les limites](TOUCH-ID.md). Dernier commit de code `9f8a9af`.
Consulter `git log -1 --oneline` pour la dernière mise à jour documentaire.
Le chantier S3 et son vérificateur local non suivi restent indépendants.

* Diagnostic en lecture seule. GEN 11 active, Linux 6.18.70, deep, iBridge
  en configuration 1, interfaces de la configuration 2 annoncées. FDRData
  inconnu car sudo demande un mot de passe. Aucun accès au contenu.
* Sources épinglées, quatre modules et courtier compilés. Récupération
  en ligne et chargement tardif du sélecteur retirés. Voir `touchid/`,
  `modules/touchid.nix`, `flake.nix`, `tests/test_touchid.py` et le
  contrôle des fichiers privés. Aucun changement de main ou du système.
* Échecs résolus pendant la construction. Chemins Rust hors NixOS,
  dépendances de récupération, certificats des modules, règle PAM GDM
  implicite, destinations Polkit et systemd du paquet portable. Un essai
  hors ligne a manqué de dépendances, construction reprise avec le cache.
  Libgit2 local refuse le format Git SHA-256. Utiliser une exportation
  de HEAD et une référence explicite `path:.` comme dans le guide.
* Succès de `nix flake check`, ShellCheck, 53 tests Python, 401 tests Rust,
  protocole libfprint, compilation portable hors ligne et trois systèmes.
  Vérifications par `touchid/verify-system.sh` et `systemd-analyze verify`.
  La suite complète fprintd et les tests physiques restent à faire.
* Les trois variantes finales conservent les pilotes audio, Wi-Fi,
  Thunderbolt et les fichiers PAM identiques à GEN 11. Limite systemd-boot
  vérifiée à 3 contre 5 dans GEN 11. XZ CRC32, contenu décompressé et
  microcode identiques aux images Zstd de chaque variante. L'image display
  occupe 40 385 420 octets pour 43 614 208 disponibles avant toute écriture.
  Aucune installation. La génération 7 reste un profil à conserver, mais
  ne serait plus affichée dans le menu après installation.
* Reprise. Vérifier les fichiers de secours et la présence du fichier
  FDRData par `touchid/preflight.sh` avec la candidate display. Demander
  accord avant installation. Tester d'abord l'affichage sans biométrie.
  Ne jamais réassocier l'iBridge à chaud. Ne pas importer de calibration,
  enrôler, supprimer, activer PAM ou suspendre sans accord explicite.

---

# Reprise du travail au 26 décembre 2026

Archive de travail historique / Historical work log. [État actuel / Current status](STATUS.md) · [Reprise / Handoff](GEN8.md)

Ne jamais reproduire le rebind HID ayant provoqué l’Oops.

## Diagnostic et correctifs

- Lecture du pilote T1 épinglé à 20d65c7, du relais PM iBridge et des PR upstream 1 et 5. Le démarrage accepte une interface de mode seule, la reprise exigeait deux interfaces et le rappel de reprise ordinaire manquait. La veille effaçait aussi le drapeau utilisé pour décider de désinscrire le gestionnaire. Cela permet une double inscription. La trace confirme la double insertion, sans prouver l’ordre des rappels sur la machine.
- Le patch sépare la réservation des ressources de l’état actif, traite les deux reprises T1, préserve les exigences T2 et évite les commandes de mode sur interface suspendue au retrait. Le transfert USB réussi renvoie 1 alors que le worker attend 0. Le patch normalise le résultat, refuse un transfert vide et ignore le cache d’affichage sans effet sur T1.
- Audio CS8409 à 1931615, analyse des PR 228 et 249. Le retour PCI D0 et la restauration des registres HDA ne garantissent pas la programmation des amplificateurs. Perte GPIO plausible, non confirmée. Variante optionnelle adaptée de la PR 249 avec contrôles des lectures invalides et conservation de la référence initiale. Voir [audit bilingue et sources](RESUME-AUDIT.md).

## Fichiers

- Pilotes et adaptation des en-têtes Linux 7.x dans `packages/touchbar.nix`, `packages/t1-resume.patch`, `packages/cs8409.nix`, `packages/cs8409-resume.patch`, `scripts/adapt-cs8409-patch.py`.
- Dérivations, tests et CI dans `flake.nix`, `tests/t1-lifecycle.c`, `tests/cs8409-resume.c`, `.github/workflows/ci.yml`.
- Documentation dans `README.md`, `README.en.md`, `docs/RESUME-AUDIT.md` et le présent fichier.

## Vérification locale

- Kbuild réussi pour T1, CS8409 standard et variante GPIO sur 6.12.123, 6.18.70, 7.3.10 et 7.4. Les deux séries 7.x restent limitées à la compilation.
- 19 tests Python, ShellCheck, tests C des transitions T1/T2, retour USB et prédicat GPIO des deux en-têtes réussis. Les tests utilisent des extraits de code avec fonctions simulées. Résolution des modules vérifiée dans l’arbre agrégé. Les deux exécutions de nix flake check ont réussi avant la rédaction de ce fichier.

## Deuxième série

- T1, correction du pointeur de journalisation après échec de détection. Les fichiers `tests/probe-stubs.h` et `tests/probe-check.h` complètent le test C. Six erreurs injectées, puis détection simulée réussie et nettoyage à l’état suspendu. Les compteurs de ressources reviennent à zéro. Les rappels entre interfaces distinctes restent à qualifier.
- CS8409, vérification des quatre sources HDA. La récupération optionnelle exige désormais RESUME ou RESTORE et une perte GPIO. ON et THAW ne déclenchent aucune lecture GPIO dans le test. Le premier réveil différé peut encore porter l’événement de reprise système.
- Les douze sorties Kbuild et les deux tests C ont réussi. Deux nouvelles candidates 6.18.70 ont été construites sans activation. Même image noyau, mêmes paramètres et mêmes modules T1. Comparaison du codec standard et de la récupération conditionnelle. Les six contrôles vermagic correspondent au noyau.

## Mise à jour après le démarrage de la génération 4

La génération 4 avec T1 corrigé et CS8409 standard a démarré. La qualification S3 a échoué. Les résultats détaillés et les critères de reprise du travail sont dans [S3-FIELD-TEST.md](S3-FIELD-TEST.md). Ne pas répéter l’essai.

Sur la branche `fix/alpine-ridge-pci`, la candidate SXFP a été construite séparément avec le même noyau, les mêmes paramètres et les mêmes modules T1, audio et Wi-Fi que la génération 4. Le module thunderbolt est remplacé dans updates. Vérifier les liens et la disponibilité des sources locales avant tout essai. Cette candidate ne doit pas être combinée à la variante GPIO pendant la qualification Thunderbolt. Aucune activation ni veille effectuée pendant sa préparation.

## 27 décembre 2026 — Réveil S3 / S3 wake

Linux 6.18.70, capot ouvert / lid open. Quatre captures complètes / four complete traces.
Durées estimées par différence des horloges réelle et monotone du journal, recoupées avec ftrace (boot).
Estimated sleep times from journal realtime minus monotonic deltas, cross-checked with ftrace.

| LID0 | Sommeil / sleep | Réveil signalé / reported wake | Δ GPE6F |
|---|---:|---|---:|
| Activé / enabled | 3.72 s | Spontané / spontaneous | 1 |
| Désactivé / disabled | 55.56 s | Manuel / manual | 0 |
| Désactivé / disabled | 22.45 s | Spontané / spontaneous | 0 |
| Désactivé / disabled | 92.70 s | Manuel / manual | 0 |
| Désactivé / disabled | 123.78 s | Bouton d’alimentation / power button | 0 |
| Désactivé / disabled | 125.90 s | Bouton d’alimentation / power button | 0 |
| Désactivé / disabled | 124.07 s | Bouton d’alimentation / power button | 0 |
| Activé / enabled | 3.30 s | Spontané / spontaneous | 1 |

Les trois essais de deux minutes ont réussi. Les deux contrôleurs xHCI externes se réinitialisent
à chaque reprise. Le réveil à 22,45 s empêche de conclure à la stabilité.
LWE0 valait déjà 0x01 avant les six essais sans LID0 et n’a pas changé.
La notification du capot du témoin apparaît pendant la reprise. La source reste inconnue.
Aucune désactivation permanente. Utiliser une seule veille surveillée par essai, sans changer secteur,
périphériques ni position du capot. Noter le geste de réveil et arrêter au premier réveil spontané.

All three two-minute trials passed. Both external xHCI controllers reinitialized on each resume. A spontaneous wake after 22.45 seconds rules out reliable
prevention by disabling lid wake alone. LWE0 was already 0x01 before each lid-disabled trial.
The control lid event occurred during resume. The trigger remains unknown.
Keep lid wake enabled by default. Supervise each trial, hold power, peripherals and lid position
constant, record how the machine woke and stop on the first spontaneous wake.

### Contre-épreuve / Control

Les deux réveils spontanés avec LID0 activé ont donné WKRS 0x19 et une notification
PNP0C0D pendant la reprise. La signification exacte de 0x19 reste inconnue.
Le huitième cycle a duré 14,25 s dont 3,30 s de sommeil estimé.
Le [service expérimental](../scripts/lid-wake.sh) est désactivé par défaut.
Pour une future génération de test avec le profil complet sous Linux 6.18.70 uniquement,
ajouter l’option ci-dessous. La retirer pour revenir au comportement initial.

Both spontaneous wakes with LID0 enabled showed WKRS 0x19 and a lid notification
during resume. The meaning of 0x19 remains unknown. The eighth cycle lasted 14.25 s
including an estimated 3.30 s asleep. For a future Linux 6.18.70 full-profile test
generation only, opt in below. Remove the setting to revert.

```nix
hardware.macbookpro143.power.suppressOpenLidWake = true;
```

Le service laisse intact un capot déjà fermé ou un réveil déjà désactivé.
Si la veille commence capot ouvert, une ouverture ultérieure peut ne pas réveiller
le Mac pendant ce cycle. Utiliser le bouton d’alimentation. La restauration par
ExecStopPost reste à tester sur la machine, y compris après annulation de la veille.

The hook skips a closed lid or an already disabled wake setting. If sleep starts
with the lid open, closing and reopening it may not wake this cycle. Use the power
button. The new systemd hook and its abort cleanup still require physical testing.
The eight trials used the diagnostic script only. No permanent change was applied.

### GEN 11 — Contournement insuffisant / Insufficient workaround

Deux démarrages, sept entrées S3 confirmées. Les journaux attestent sept paires
désactivation/restauration du réveil LID0 et sept paires SOCW. Sommeil estimé
en secondes par différence des horloges du journal, dans l’ordre des essais.

| Démarrage / Boot | systemctl | sudo systemctl |
|---|---|---|
| 1 | 2.71, 3.62 | 38.93 |
| 2 | 4.22, 3.26 | 3.93, 3.48 |

Le premier démarrage a produit 33 délais dépassés brcmf_msgbuf_query_dcmd après la
troisième reprise, le premier à +2,19 s. Aucun sur les quatre cycles du deuxième
démarrage lors du relevé. La reprise rapide persiste même sans incrément du GPE6F.
Ne pas généraliser le contournement. L’essai initial désactivait LID0 avant la
demande systemd, avec lectures EC, ftrace et messages PM. Le service intervient
après la demande. Comparer à nouveau le script sur le même démarrage. Sur GEN 11,
le mode --test-lid-on n’est plus un témoin valide car le service désactive LID0.

Both boots show paired LID0 and SOCW hooks for all seven S3 cycles. Using sudo did
not reliably prevent short sleep. After resume three on boot one, 33 Wi-Fi command
timeouts began 2.19 seconds after suspend exit. None were observed on boot two
during the four trials. The early wake persists without a GPE6F increment.
The original diagnostic also reads the EC, enables PM logging and tracing, and
disables LID0 earlier than the service. Repeat it on the same boot before drawing
conclusions. GEN 11 overrides --test-lid-on during suspend, invalidating that control.

### Sources et prochain contrôle / Sources and next control

Le [témoignage du 10 octobre sur le 14,3](https://github.com/omacom/omarchy/issues/12194)
rapporte des réveils rapides persistants, même après réduction des sources autorisées.
La proposition Linux « ACPI: PCI: take native PME control on Apple machines »
concerne la détection USB-C en gestion d'énergie à l'exécution. Le [rapport T1](https://github.com/standardagents/t1bridge/issues/68)
porte sur s2idle. Aucun de ces résultats ne valide un correctif S3 sur notre machine.

Reference AML maps XHC1, XHC2 and XHC3 to the same GPE 0x6D, several PCIe
bridges and ARPT to 0x69, and EC, BLTH, ADP1 and LID0 to 0x6F.
The October 10 report on the 14,3 describes persistent early wake. The PME
proposal targets runtime USB-C hotplug and the T1 report covers s2idle.
Neither establishes a fix for our S3 failures. Compare one supervised
`--test-lid-off` run on GEN 11 with the ordinary systemd runs before considering
the [unloaded, build-only observer](../qualification/early-wake/README.md).

### GEN 11 — Secteur ou batterie / AC versus battery

Sur le deuxième démarrage, les cycles 1 à 5 sur secteur selon l’utilisateur ont
duré 4,22, 3,26, 3,93, 3,48 et 3,60 s. Les trois suivants sur batterie ont duré
62,53, 65,96 et 65,13 s, avec réveil manuel. Le même script --test-lid-off a été
utilisé aux cycles 5 et 6. Le cycle 8 demandé avec --test-lid-on n’est pas un
témoin valide. Le journal systemd confirme la désactivation temporaire de LID0.
Les anciens relevés n’enregistraient pas ADP1 par cycle. Ne pas attribuer ces
réveils au capot, au chargeur ou au contrôleur USB-C sans comparaison supplémentaire.

On the second boot, five reportedly plugged-in trials lasted 3.26–4.22 seconds.
After unplugging, three manual wakes followed 62.53–65.96 seconds asleep.
Trials 5 and 6 used the same lid-off script. The GEN 11 hook disabled lid wake
even on trial 8, invalidating the lid-on control. The script now refuses that
combination and records ADP1 and BAT0 before and after each trial. Check power
without suspending with `bash qualification/wake-s3.sh --power-status`.
Next control: reconnect the same charger to the same port, keep the same lid
position and peripherals, then compare one ordinary supervised systemd suspend.
Do not connect or disconnect during sleep. No AC-specific workaround is enabled.

### GEN 11 — alimentation USB-C / USB-C power

Ordre fourni par l’opérateur, durées estimées par différence des horloges
réelle et monotone du journal. Les ports ne sont pas identifiés par le noyau.

| Port du chargeur / Charger port | S3 | Résultat / Outcome |
|---|---:|---|
| Haut gauche / upper left | 3.02 s | Automatique / spontaneous |
| Haut droit / upper right | 3.95 s | Automatique / spontaneous |
| Bas droit / lower right | 38.31 s | Manuel / manual |
| Bas gauche / lower left | — | Entrée refusée / suspend aborted |

Après le troisième essai, première expiration de commande Broadcom à +2,17 s,
29 au total. L’essai suivant échoue en deep puis s2idle faute de réponse D3
(-5), avec aussi une erreur AMD (-22) en s2idle. Le réveil automatique reste
inexpliqué. Le port inférieur gauche doit être retesté seul avec Wi-Fi sain.
Le script de qualification refuse désormais les essais après une expiration
msgbuf ou D3 pendant ce démarrage. Aucun changement de la veille système.

The previous boot also showed a manual wake after about 39 seconds followed
by query timeouts at +2.19 s. Both failures lacked the usual firmware and FEM
restore messages. Instrument brcmf_pcie_pm_leave_D3 to distinguish hot resume
from reprobe before changing recovery policy. Missing messages alone cannot
prove which path ran. The next deep attempt failed in brcmf_pcie_pm_enter_D3
before S3. Retest lower left alone with healthy Wi-Fi, same charger and lid
position. Stop at the first timeout. No port-specific fix is established.

### GEN 11 — contre-essai bas gauche / lower-left retest

Après redémarrage, chargeur en bas à gauche selon l’opérateur. Entrée deep,
reprise ACPI confirmée, sommeil estimé à 3,12 s, réveil spontané. Le service
a bien désactivé puis restauré le réveil LID0. Restauration FEM observée,
aucune expiration msgbuf ou D3 au relevé. Ce résultat remplace le premier
essai invalide pour ce port. Ne pas généraliser à partir du seul réveil manuel
en bas à droite.

Open-lid wake suppression did not prevent spontaneous wake. Keep it off by
default. Qualify any replacement with power.suppressOpenLidWake disabled,
alternating AC and battery under otherwise identical conditions. Verify normal
lid close/open and power-button wake before retiring the experimental hook.
Preserve audio, T1 and Wi-Fi changes independently.

### Traces secteur / AC tracing

11 captures relues. Aucun événement rtc_set_alarm ou alarmtimer_fired enregistré.
Les essais de 3,60 s et 62,53 s ont tous deux WKRS=0 et les mêmes deltas
GPE50/55/56/6F. La DSDT locale associe ADP1._PSW à EWAI/EWAR sous Darwin
et _Q21 à la notification secteur. ADP1 est déjà désactivé comme source
de réveil. Lire ces bits après reprise ne prouve pas leur valeur pendant S3.

Optional supervised test on the reference kernel only, with explicit consent:
`sudo bash qualification/wake-s3.sh --power-s3`. Keep charger and lid fixed.
This adds EACP/EWAI/EWAR reads and seven filtered function probes in the
private trace instance. No global function tracer. Check the calls relative
to acpi_suspend end, especially brcmf_pcie_pm_leave_D3 versus remove/probe.
Notifications after resume can be consequences. Zero calls cannot prove
absence of an electrical event. Keep raw logs private. Stop on Wi-Fi loss.
47 Python tests, Bash syntax and ShellCheck passed. Hardware trial pending.

Related evidence, not equivalent fixes:
[Apple power settings](https://github.com/apple-oss-distributions/PowerManagement/blob/main/pmset/pmset.1),
[OCLP hibernation](https://github.com/dortania/OpenCore-Legacy-Patcher/issues/72),
[Alpine Ridge](https://github.com/orospakr/linux-apple-alpine-ridge-suspend),
[AMD resume](https://github.com/paskaz/mbp143-linux-suspend-fix),
[BCM43602 on another model](https://github.com/omacom/omarchy/issues/17124).
