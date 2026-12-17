# Laboratoires documentaires

Depuis la racine du dépôt, activez [l’environnement Python](../README.md#prise-en-main). La commande commune exécute uniquement des essais locaux. Elle ne demande aucune clé, ne propose pas `--envoyer` et ne modifie pas le corpus actif.

## Choisir une vérification

| Question | Commande | Ce que le résultat permet de vérifier |
| --- | --- | --- |
| La chaîne expérimentale rejoue-t-elle les cas attendus ? | `python -m laboratoires assistant` | Six questions fictives et des incidents simulés, avec vérification groupée |
| Pourquoi une réponse est-elle partielle ? | `python -m laboratoires assistant --cas PART-1` | Détail du cas SA/SG et absence de date d’adoption |
| Quels passages l’enrichissement a-t-il ajoutés ou perdus ? | `python -m laboratoires corpus` | Lot E V2.2, 40 puis 47 passages sur 191 questions |
| Quels passages remontent pour chaque question ? | `python -m laboratoires corpus --details` | Classement avant et après, avec identifiants pour cibler ensuite `--cas` |
| Que contenait une ancienne session de paires ? | `python -m laboratoires relecture --session "$SESSION"` | Relecture des sorties déjà enregistrées, arrêt au premier résultat absent |

Pour la dernière commande, définissez `SESSION` avec le chemin du répertoire d’essai existant, conservé hors du dépôt. Sans ce répertoire, utilisez les tests de relecture avec données fictives. Les autres commandes ne dépendent d’aucune session antérieure.

La comparaison historique du lot B reste accessible avec `python -m laboratoires.essai_enrichissement_corpus --lot B`. Elle utilise les deux corpus figés de 16 puis 40 passages.

## Interpréter le résultat

- **Assistant** utilise des verdicts prédéfinis et des volets annotés. Les compteurs de génération et de vérification sont simulés. Pour le flux réellement intégré, exécutez les tests ci-dessous et consultez le [schéma des échanges](../docs/ASSISTANT_V2_1.md).
- **Corpus** mesure la présence des passages attendus. Une question sans réponse peut tout de même retourner un extrait lexicalement proche. La mesure ne juge ni la génération ni l’abstention.
- **Relecture** compare les résultats enregistrés pour les découpages annotés et automatiques. Elle ne répète pas la génération et ne complète pas une session incomplète.

```bash
python -m pytest -q tests/test_interface_assistant.py tests/test_reponse_auditee.py tests/test_assistant_groq.py
python -m pytest -q tests/test_laboratoires.py tests/test_essai_enrichissement_corpus.py tests/test_essai_paires_reel.py
```

## Retrouver les essais historiques

| Usage | Entrées d’origine |
| --- | --- |
| Recherche lexicale et variantes | [Comparaison](essai_comparaison_lexicale.py), [variantes](essai_variantes_lexicales.py), [recherche interactive](laboratoire_recherche.py) |
| Extraction et revue de passages | [Six formats](../docs/ASSISTANT_V2_1.md#extraction-pour-la-revue-documentaire), [enrichissement et cas COR-06](essai_enrichissement_corpus.py) |
| Intentions et génération | [Classification](essai_classification.py), [comparaison des consignes](essai_assistant_groq.py) |
| Volets, citations et couverture | [Chaîne expérimentale](essai_chaine_documentaire.py), [paires](essai_paires_reel.py), [couverture](controle_couverture.py) |
| Rendez-vous et stockage | [Fidélité des questions](essai_fidelite_rendez_vous.py), [stockage navigateur](essai_stockage.py) |

Les modules d’origine conservent leurs options pour reproduire les [protocoles datés](../docs/RECETTE_V2_1.md). Certains prennent en charge des appels distants. Vérifiez le mode et les données avant toute exécution directe. La recette courante ne demande pas de rejouer toutes les variantes.
