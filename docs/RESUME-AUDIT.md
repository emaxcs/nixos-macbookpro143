# MacBookPro14,3 · Linux 6.18.70 · T1

[Synthèse GEN 7 et GEN 8 / Current evidence](HARDWARE.md) · [Ordonnancement systemd / systemd ordering](SOCW-RESUME.md). Les constats datés ci-dessous décrivent des essais distincts. / Dated observations below cover separate trials.

## Français

**Veille non qualifiée.** Après un Oops, enregistrer le travail et redémarrer normalement. Éviter la veille, le détachement et rattachement HID et le déchargement des pilotes. Ne pas automatiser ces opérations.

Sur secteur, la Touch Bar et les haut-parleurs fonctionnent au démarrage puis peuvent rester inactifs à la reprise S3. Le rattachement manuel ultérieur a provoqué un Oops dans input_register_handler appelé par appletb_probe (list_add double add). La perte initiale du son et de la Touch Bar précède ce crash.

Le pilote accepte une interface de mode seule sur T1 au démarrage. La veille efface active. La reprise après réinitialisation exige les deux interfaces. La suppression dépend de active pour désinscrire le gestionnaire. Si active reste faux, une nouvelle détection peut donc tenter de réinscrire le gestionnaire. La trace confirme la double insertion. La séquence exacte des rappels de reprise reste à vérifier.

Un test C isolé a compilé les deux fonctions de transition et appletb_reset_resume avec des fonctions noyau simulées. En partant de l’état suspendu simulé, le cas T1 à une interface reste inactif, la condition de nettoyage échoue et la réactivation est ensuite autorisée. Avec deux interfaces prêtes, la reprise réactive le pilote. Ce test ne charge aucun module.

Le contrôleur audio est revenu en D0 sans son. La détection ALSA ne confirme pas la restauration du codec ou des amplificateurs. Les contrôleurs USB Alpine Ridge ont également disparu après S3. La Touch Bar dépend du contrôleur USB interne. Aucun lien causal commun n’est démontré. Les essais s2idle ont donné des résultats irréguliers pour le trackpad.

## English

**Suspend is unqualified.** Save work and reboot normally after an Oops. Avoid suspend, HID detach/reattach and module unloading. Do not automate these operations.

On AC, speakers and Touch Bar worked at boot but failed after S3. A later manual HID reattach triggered a kernel double insertion in input_register_handler via appletb_probe. Both symptoms preceded the crash.

T1 activation accepts a mode interface alone. Suspend clears active. Reset-resume requires both interfaces. Removal gates handler cleanup on active. A subsequent probe may register an existing handler again. The trace confirms double insertion. The exact resume callback sequence remains unknown.

An isolated C check compiled both transition helpers and appletb_reset_resume with kernel stubs. From simulated suspend, a mode-only T1 stayed inactive, skipped the cleanup predicate and allowed another activation. Two ready interfaces restored active. No kernel module was loaded.

Audio remained silent in D0 despite ALSA detection. Codec and amplifier recovery remain unverified. Alpine Ridge USB controllers disappeared after S3. The Touch Bar uses internal USB. No common cause established. Trackpad results varied under s2idle.

## Sources et travaux à valider / Sources and next checks

- [T1 activation and cleanup](https://github.com/AJ-dev-i60/t1-touchbar/blob/20d65c7b0fe6d05ea9734f869b27384a62de5109/apple-ib-drv/apple-touchbar.c#L1076-L1115) · [handler ownership](https://github.com/AJ-dev-i60/t1-touchbar/blob/20d65c7b0fe6d05ea9734f869b27384a62de5109/apple-ib-drv/apple-touchbar.c#L1251-L1300) · [power callbacks](https://github.com/AJ-dev-i60/t1-touchbar/blob/20d65c7b0fe6d05ea9734f869b27384a62de5109/apple-ib-drv/apple-touchbar.c#L1327-L1475)
- [iBridge forwards resume and reset-resume separately](https://github.com/AJ-dev-i60/t1-touchbar/blob/20d65c7b0fe6d05ea9734f869b27384a62de5109/apple-ib-drv/apple-ibridge.c#L249-L279). Check both paths, preserve T2 requirements and track registration separately from power state.
- [CS8409 resume](https://github.com/davidjo/snd_hda_macbookpro/blob/1931615d723899f64b352e9e7ed2368c21c49728/patch_cirrus/cirrus_apple.h#L1671-L1692). Verify codec initialization and amplifier state separately.
- [PCI D0 transition](https://github.com/gregkh/linux/blob/v6.18.70/drivers/pci/pci.c#L1340-L1375). Check PCI accessibility separately from runtime power policy.

## Correctifs candidats / Candidate fixes

### Français

Le patch T1 adapte les [PR 1](https://github.com/AJ-dev-i60/t1-touchbar/pull/1) et [5](https://github.com/AJ-dev-i60/t1-touchbar/pull/5). Le pilote réserve les ressources de la détection jusqu’au retrait ou à l’échec de la détection. La veille ne libère plus cette réservation. Les deux rappels de reprise acceptent le T1 sans interface d’affichage. Le T2 conserve ses deux interfaces et sa reprise après réinitialisation. Un transfert USB d’un octet valide le mode, un transfert vide renvoie EIO. Sur T1, le cache d’affichage seul ne filtre plus les touches.

La correction audio Gen 7 adapte la [PR 249](https://github.com/davidjo/snd_hda_macbookpro/pull/249) (200489c79d8ab5203805972f60d3dec918120506). Le chemin habituel restaure les registres HDA sans rejouer la séquence de démarrage. La variante compare le masque et la direction GPIO au démarrage et à la reprise. Elle ignore les lectures à tous les bits à un, conserve la référence initiale et laisse les compteurs intacts si la réinitialisation échoue. La comparaison ne se fait que pour PM_EVENT_RESUME et PM_EVENT_RESTORE. Le premier réveil différé du codec après une veille peut encore porter cet événement. Elle ne mesure pas directement l’état des amplificateurs. Cette récupération GPIO est la correction audio retenue pour Gen 7 : elle est activée dans le paquet audio de cette génération et a permis de retrouver les haut-parleurs internes et le microphone après S3 sur la machine de référence. La sortie casque n’est pas qualifiée. Gen 8 doit conserver cette variante sans la réinitialiser ni la remplacer par le pilote audio standard.

Les tests C compilent des extraits des sources patchées avec des doublures. Ils vérifient les transitions, le résultat USB et la décision GPIO. Ils ne simulent ni la concurrence du noyau, ni les transferts matériels, ni la récupération effective. Le retour des contrôleurs Alpine Ridge et le trackpad restent à qualifier séparément. Ne pas reproduire le rattachement HID.

### English

The T1 patch adapts upstream PRs 1 and 5 linked above. Probe reserves setup until removal or rollback, independently of suspend. Both resume paths support mode-only T1. T2 still requires both interfaces and retains reset recovery. A one-byte USB transfer commits the mode, an empty transfer returns EIO, and the display cache alone no longer suppresses T1 keys.

The Gen 7 audio fix adapts PR 249 linked above. Regular HDA register restoration does not replay boot setup. The variant checks GPIO mask and direction against the probe baseline, ignores all-ones reads, retains the original baseline and preserves stream counters on setup failure. Only PM_EVENT_RESUME and PM_EVENT_RESTORE permit the comparison. A deferred first wake after system sleep may still carry that event. GPIO values do not directly measure amplifier state. This GPIO recovery is the Gen 7 audio fix: it is enabled in that generation's audio package and restored internal speakers and microphone after S3 on the reference machine. Headphone output is not qualified. Gen 8 must preserve this variant rather than reverting to the standard audio driver.

C tests compile patched source fragments with stubs for lifecycle transitions, USB results and GPIO decisions. They cannot establish kernel concurrency safety, hardware transfers or actual recovery. Alpine Ridge and trackpad recovery require separate investigation. Never reproduce the HID reattach.

### Vérification locale / Local verification

Kbuild OK (T1, CS8409, CS8409 GPIO) · 6.12.123, 6.18.70, 7.3.10, 7.4.
7.3 et 7.4 restent réservés à la compilation / 7.3 and 7.4 remain build-only.

```bash
nix flake check path:. --no-update-lock-file
nix build --no-link path:.#{touchbar,cs8409,cs8409-resume}{,-lts612,-stable73,-latest}
```

### Échecs de détection et alimentation / Probe failures and power

Une erreur après l’affectation de `log_dev` pouvait laisser un pointeur vers un périphérique dont la détection avait échoué. Le retrait et les échecs partagent maintenant le nettoyage sous verrou. La référence USB est libérée après déverrouillage. Les tests injectent des erreurs de lecture HID, extraction des rapports, démarrage, ouverture, enregistrement du gestionnaire et création sysfs. Ils exécutent les fonctions de détection et de retrait du code patché avec des substituts en espace utilisateur. Le verrou HID est propre à chaque périphérique. Il ne prouve pas la sérialisation des deux interfaces.

Le [signalement T1 nº 4](https://github.com/AJ-dev-i60/t1-touchbar/issues/4) décrit un écran noir malgré le message de reprise. L’alimentation ACPI reste une hypothèse distincte. La protection `skip_acpi_power=1` est conservée en raison du risque de blocage. Aucun appel SOCW ajouté.

A failed probe could leave `log_dev` pointing to the failed device. Removal and rollback now share locked cleanup and release the USB reference outside the lock. Userspace tests inject failures at HID parse, report extraction, start, open, handler registration and sysfs creation. HID locking is per device and cannot establish cross-interface serialization. Upstream issue 4 reports a dark bar despite a resume message. ACPI power remains a separate hypothesis. The hard-lock safeguard stays enabled.

Sources Linux consultées / Linux sources reviewed
- [HID 6.18.70](https://github.com/gregkh/linux/blob/v6.18.70/drivers/hid/hid-core.c#L2865-L2910)
- [HDA 6.12.123](https://github.com/gregkh/linux/blob/v6.12.123/sound/pci/hda/hda_codec.c#L2914-L3038), [6.18.70](https://github.com/gregkh/linux/blob/v6.18.70/sound/hda/common/codec.c#L2874-L3014), [7.3.10](https://github.com/gregkh/linux/blob/v7.3.10/sound/hda/common/codec.c), [7.4](https://github.com/torvalds/linux/blob/v7.4/sound/hda/common/codec.c)

Pour construire la seconde candidate, appliquer cette extension au système de référence lors de l’évaluation uniquement. Conserver la même version du noyau et du pilote T1. / Apply this extension to the reference system at evaluation time only. Keep the kernel and T1 build identical.

```nix
system: (system.extendModules {
  modules = [ ({ lib, ... }: {
    hardware.macbookpro143.audio.package = lib.mkForce
      (system.config.hardware.macbookpro143.audio.package.override {
        resumeRecovery = true;
      });
  }) ];
}).config.system.build.toplevel
```
