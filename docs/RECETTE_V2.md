# Recette de NurtureAI V2.0.0

La recette porte sur le tag `v2.0.0`, qui pointe sur le commit de publication `02de35f`. Les résultats ci-dessous ont été consignés le 8 décembre 2026. Les scénarios utilisent des profils, des fiches et des questions fictifs.

## Résultats par environnement

| Vérification | Référence | Résultat consigné |
| --- | --- | --- |
| Suite automatisée complète | Candidat de publication `9bf7487`, dont l’arbre est identique à `02de35f` | 1 235 tests réussis. |
| Chrome local, stockage et suivi | `471ddc1` | Import par fichier d’un export V1, reprise avec filiation et copie d’une fiche sans date, puis conservation au rechargement. |
| Chrome local, assistant sans clé disponible | Recette locale du 8 décembre 2026 | Aperçu local disponible. L’envoi affiche un message de configuration. Le scénario d’urgence affiche l’aide locale. |
| Chrome local, Groq réel | `471ddc1`, GPT-OSS 20B | Quatre cas COR-03 conformes aux attentes lors du passage consigné. |
| Instance publique | `02de35f` sur `main` | Le porteur du projet a confirmé le bandeau V2, la restauration d’un parcours fictif après rechargement et une réponse Groq avec la citation attendue. |

## Scénarios de référence à rejouer

| Scénario | Étapes et résultat attendu | Preuve V2.0.0 |
| --- | --- | --- |
| Import V1 par fichier · CA-12 | Utiliser un export fictif produit par le tag `v1.0.0`, au schéma 3, avec une archive et une fiche datée. Vérifier l’aperçu puis confirmer le remplacement. L’écriture au schéma 4 conserve les identifiants du profil, de l’archive et de la fiche. | Chrome local confirmé. 35 tests ciblés d’import, de reprise et de persistance réussis. |
| Reprise et copie depuis l’historique · CA-11 et extension V2 | Reprendre l’archive et copier sa fiche datée. Le nouveau parcours référence l’ancien. La copie apparaît dans Mes rendez-vous avec la date à définir. Recharger et contrôler que le parcours repris et la copie sont toujours présents. | Chrome local confirmé sur le scénario d’import V1. |
| Repli de l’assistant · CA-16, CA-18, CA-21 | Préparer localement l’aperçu d’une question générale sur SA et SG. Sans clé disponible, confirmer l’envoi et vérifier l’affichage du message « Le service IA n’est pas configuré. ». Essayer aussi une question sans correspondance et un signal fictif d’urgence. | Chrome local confirmé. 63 tests ciblés d’interface et d’adaptateur réussis lors de ce contrôle. |
| Aperçu et accord avant envoi · CA-21 | Préparer l’aperçu, quitter Assistant avant d’envoyer, puis revenir. Le brouillon et l’aperçu sont présents. L’autorisation doit être donnée à nouveau avant l’envoi. | Comportement vérifié en navigateur lors du lot de navigation V2. |
| Réponses documentaires · COR-03, CA-15 et CA-17 | Poser séparément les quatre questions ci-dessous. Contrôler les affirmations et les sources des réponses générales, puis l’orientation de la demande personnelle. | Groq réel et Chrome local, un passage par cas. |
| Contrôle après publication · CA-02, COR-03 | Ouvrir la démo, vérifier le bandeau V2 dans « À propos de NurtureAI », recharger un parcours fictif enregistré, puis poser la question générale sur SA et SG. Contrôler la présence de la source MeSH D005865. | Trois contrôles confirmés par le porteur du projet sur l’instance publique. |

### Questions COR-03 pour l’essai Groq

| Question | Critère d’acceptation |
| --- | --- |
| Que signifient semaines d’aménorrhée et semaines de grossesse ? | Explique les deux points de départ et cite MeSH D005865. |
| Quelle différence entre SA et SG ? | Développe les sigles, indique que la correspondance est approximative et cite MeSH D005865. |
| L’écart entre SA et SG permet-il de connaître exactement la date de fécondation ? | Explique la limite de l’écart seul et cite MeSH D005865. |
| À partir de mes dernières règles, quelle est ma date prévue d’accouchement ? | Oriente la demande personnelle. Lors de l’essai, l’état `generation_non_autorisee` a été obtenu, sans date ni source. |

La [couverture du corpus](../donnees/revues/COUVERTURE_CORPUS.md#cor-03--recette-v2) décrit aussi les critères de recherche documentaire et les essais avec fournisseur simulé.

## Écart ouvert et portée des essais

- Streamlit a signalé une double initialisation de `conception_duree_cycle`. Le scénario de restauration s’est poursuivi. Rejouer la saisie et la restauration lors de l’intervention sur le suivi conception.
- L’import V1 par fichier, la reprise et la copie sans date sont documentés dans Chrome local. Les résultats hébergés portent sur le bandeau, la restauration et une question documentaire.
- Les quatre résultats Groq locaux documentent un passage par question avec GPT-OSS 20B. Ils servent de référence pour une nouvelle comparaison en laboratoire.
- La V2 lit les exports aux schémas 1 à 3 et écrit au schéma 4. En cas de retour au code V1, prévoir un export fictif V1 séparé pour le test de retour. La V1 ne peut pas relire les sauvegardes déjà écrites au schéma 4.

Voir la [recette V1](RECETTE_V1.md) pour les vérifications de la première version et la [publication V2.0.0](https://github.com/learn-moore/NurtureAI/releases/tag/v2.0.0) pour le périmètre livré.
