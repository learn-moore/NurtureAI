# Lot A · Tests urinaires LH dans le parcours conception

Décision de conception proposée le 17 décembre 2026 pour la [V2.2](CADRAGE_V2_2.md). Les règles ci-dessous définissent le futur affichage. Elles ne constituent ni une validation clinique ni un changement du moteur actuel.

## Ce que le résultat permet de dire

| Source et portée | Conséquence pour NurtureAI |
| --- | --- |
| [HAS, Santé sexuelle et reproductive, volet 1, juin 2026, R28](https://www.has-sante.fr/upload/docs/application/pdf/2026-07/dir3/sante_sexuelle_et_reproductive_-_recommandations_volet_1_fertilite_et_sante_globale_2026-07-08_16-17-31_153.pdf#page=18) | La recommandation française inclut les tests urinaires LH et le suivi menstruel par application parmi les méthodes insuffisamment fiables pour prédire l’ovulation et guider les rapports. Elle motive le choix d’un affichage descriptif. |
| [FDA, test urinaire d’ovulation](https://www.fda.gov/medical-devices/home-use-tests/ovulation-urine-test) | Un test recherche une hausse de LH. La détection ne confirme pas une ovulation. Ne pas utiliser pour prévenir une grossesse. Suivre la notice du produit. |
| [MedlinePlus, test à domicile](https://medlineplus.gov/ency/article/007062.htm) | Le délai souvent cité de 24 à 36 heures après un positif est variable. Un pic peut échapper aux tests, et un faux positif est possible. |
| [ASRM, Optimizing natural fertility, 2022](https://www.asrm.org/practice-guidance/practice-committee-documents/optimizing-natural-fertility-a-committee-opinion-2021/) | Distinguer une ovulation pouvant survenir dans les deux jours suivant la hausse et la définition théorique de six jours se terminant à l’ovulation. La date réelle reste inconnue ici. |

La hausse biologique, sa détection et le premier résultat saisi sont trois événements différents. Les délais des sources ont des points de départ différents. En particulier, saisir un résultat tardivement ne date pas la hausse. Aucun de ces textes ne valide une formule combinant durée moyenne et premier positif pour cette application. Les délais restent dans l’aide générale. Aucune conversion automatique en dates personnelles.

## Règles d’ajustement proposées

**Ajuster le commentaire et les marqueurs du graphique. Conserver les deux bornes de la simulation.** La comparaison est facultative, dans le parcours conception actif. L’outil de simulation indépendant ne lit jamais les tests.

1. Reprendre [le calcul existant](../nurtureai/suivi/calculs.py). Le premier jour des règles est J1. Pour une durée moyenne D, le jour simulé est J(D − 14). La date simulée O vaut J1 + (D − 15) jours. La période illustrative va de O − 5 à O inclus. Si le jour simulé est inférieur à J6, aucune fenêtre. Conserver les contrôles de validité existants.
2. Afficher chaque test à sa date locale T avec son résultat et son heure éventuelle. Un seul marqueur dépliable par jour, avec nombre et détail de tous les tests. Ne jamais fixer une heure fictive. L’enregistrement est possible sans calcul. Sans J1, conserver l’observation au niveau du parcours en attente de rattachement explicite.
3. Pour un positif et un cycle déclaré régulier avec simulation disponible, comparer T aux bornes initiales. Avant si T < O − 5, pendant si O − 5 ≤ T ≤ O, après si T > O. Le libellé porte sur le **test**. L’écart éventuel est une différence de dates entre observation et simulation. Ne jamais en déduire une avance ou un retard biologique.
4. Si la régularité est inconnue ou irrégulière, si la date est hors de la période représentée ou si le rattachement est ambigu, conserver le journal sans comparaison chiffrée. Aucun report par modulo vers un cycle supposé. Un dépassement de la durée moyenne ne démarre pas un cycle.
5. Pour tous les résultats, le décalage appliqué à O, au début et à la fin de la période simulée vaut **zéro jour**. Ne pas calculer une moyenne des dates, une intersection ou une union de fenêtres. Aucun recalcul des prochaines règles, de la durée moyenne, de la datation de grossesse ou de la probabilité de conception.

| Observation | Affichage et comportement |
| --- | --- |
| Aucun test | Comportement V2.1 conservé. |
| Positif isolé | « Test LH positif enregistré. Une hausse de LH peut précéder l’ovulation. Ce test ne permet pas de confirmer qu’elle a eu lieu. » Ajouter la position par rapport à la simulation si disponible. |
| Négatif | « Hausse de LH non détectée par ce test. » Aucun jour exclu, aucun positif antérieur annulé. |
| Invalide ou incertain | Historique uniquement, résultat non interprété. Renvoyer à la notice. |
| Plusieurs positifs successifs ou espacés | Conserver chaque observation. Aucun regroupement biologique, seuil arbitraire, nouveau pic déduit ou choix du « meilleur » test. |
| Résultats différents le même jour | Montrer les deux résultats, sans priorité au dernier, sans conclusion unique. |
| Suppression ou correction | Recomposer le résumé à partir des événements restants. Retirer le commentaire devenu sans objet. |

**Exemple.** J1 le 1er juin, durée moyenne de 28 jours et cycle déclaré régulier. La simulation affiche le 14 juin et la période du 9 au 14. Un positif le 12 apparaît dans la période simulée. Un positif le 16 apparaît après celle-ci. Les deux dates restent visibles. Aucune nouvelle fenêtre n’est tracée. Éviter les libellés « jour sûr », « ovulation confirmée », « meilleur jour » et les rappels prédictifs.

## Données et interactions

- Saisie manuelle du résultat LH tel que lu selon la notice. Exclure les photos, dosages sanguins, scores et signaux de fertilité élevée d’un appareil multihormonal sans indication explicite de LH. Quatre valeurs, positif, négatif, invalide et incertain.
- Date du test obligatoire, heure facultative. Refuser les instants futurs selon l’horloge locale de référence et les dates impossibles. Un identifiant stable par observation permet d’éviter une double écriture lors d’une relance. Deux tests distincts le même jour sont possibles.
- Distinguer correction du J1 et saisie d’un nouveau cycle. Conserver les dates réelles lors d’une correction. Signaler les observations dont le rattachement doit être revu. Un nouveau J1 déclaré clôt la période précédente la veille. Aucun transfert silencieux de tests entre cycles ou parcours.
- La V2.1 stocke les repères courants dans ConceptionJourney. Prévoir un historique par parcours avec identifiant de cycle stable et observations datées. Ne pas déduire l’identité d’un cycle de la seule date modifiable de ses règles. Migrer les sauvegardes sans tests vers une liste vide. Tester restauration, effacement et isolation.
- Graphique et calendrier partagent la même lecture textuelle. Prévoir une légende accessible et une vue sans simulation. Aucun envoi de ces données à un fournisseur IA ou à un service de rappel. Aucune modification du corpus actif.
