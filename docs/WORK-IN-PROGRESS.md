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
