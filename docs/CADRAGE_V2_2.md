# NurtureAI V2.2 · Cadrage stratégique proposé

17 décembre 2026 · Base stable [V2.1.0](https://github.com/learn-moore/NurtureAI/releases/tag/v2.1.0) · [Recette](RECETTE_V2_2.md)

**Objectif.** Permettre de situer un test LH par rapport aux repères du cycle, de poursuivre une conversation sans confirmation répétitive et de choisir comment recevoir des rappels. L’identité visuelle accompagne ces usages dès la V2.2. Une seule publication est envisagée après validation des lots. Les arbitrages ci-dessous restent ouverts.

## Kanban et ordre de livraison

| Lot | État au cadrage | Résultat attendu | Recette |
| --- | --- | --- | --- |
| A · Tests d’ovulation | Intégré et testé en local, recette hébergée au lot G | Journal, comparaison descriptive, graphique et sauvegarde | A1–A8 |
| B · Identité | Intégré en local. Rendu ordinateur et mobile émulé contrôlé. Validation hébergée au lot G | Accueil, navigation, chat puis autres écrans | B1–B2 |
| C · Fournisseurs | Intégré localement, essais simulés. Recette réelle ouverte | Groq, OpenAI, Anthropic et Google Gemini dans un réglage commun | C1–C3 |
| D · Conversation | Intégré localement, recette hébergée à prévoir | Envoi direct, relances et maîtrise des données transmises | D1–D4 |
| E · Ameli | 47 passages actifs, 191 questions rejouées. Inventaire partiel | Inventaire délimité, sources admissibles et évaluation comparative | E1–E3 |
| F · Notifications | Rappels intégrés en local, courriel autonome simulé, push reporté | Rappels locaux et premier canal externe opérationnel | F1–F4 |
| G · Harmonisation et publication | Inventaire Git initial effectué | Nettoyage, migration, régression, documentation, CI et démo | G1–G5 |

Conserver une seule matrice de recette. Commencer en parallèle du lot A l’inventaire documentaire et le choix d’hébergement des rappels. Aucune campagne supplémentaire sans défaut à reproduire.

## A · Observation et estimation

Dans **Mon suivi → Conception**, enregistrer les résultats LH, les corriger et les comparer à la simulation facultative. Voir les [sources et règles détaillées](TESTS_LH_V2_2.md). La recommandation R28 de la HAS conduit à proposer un ajustement du commentaire et du graphique sans déplacer la date simulée ni les bornes de la fenêtre. Le recalage numérique est écarté de cette implémentation en l’absence de règle validée. Préserver le simulateur indépendant, les archives et la lecture du schéma 4.

## B · Identité

Suivre la [planche et le plan d’intégration](IDENTITE_V2_2.md). Valider d’abord les deux accueils et le chat. La reprise du kit complet n’implique pas l’affichage simultané de toutes ses variantes.

## C · Quatre fournisseurs

Remplacer « Clé Groq » par « Fournisseurs IA ». Un fournisseur actif, quatre clés personnelles indépendantes et masquées. Vérifier la clé à la saisie et distinguer accès refusé, quota, indisponibilité et modèle incompatible. Session par défaut, retrait individuel ou global. Ne pas étendre silencieusement la mémorisation locale. Aucune clé dans les exports, journaux, messages ou dépôts.

Le prototype OpenAI `7a60624` a été repris pour Responses, la limite de sortie, le refus des réponses incomplètes et la désactivation du stockage. Le transport HTTP utilise httpx et rejoint la chaîne auditée actuelle. Isoler les adaptateurs derrière un contrat commun pour intention, génération, audit et préparation de rendez-vous. Valider chaque modèle sur ce contrat avec délais, coût et erreurs maîtrisés. Garder les contrôles de citations et les urgences locales communs. Aucun transfert automatique vers un autre fournisseur. Sans clé, conserver le suivi et la recherche locale.

## D · Conversation

1. Afficher le fournisseur, le mode d’envoi et « Nouvelle conversation » près de la saisie. Au premier usage, expliquer les données transmises et proposer le choix entre aperçu local et envoi direct pour cette session. Rendre ce choix réversible.
2. En mode direct, Entrée ou la flèche envoie le message sans second bouton. Traiter les urgences explicites localement avant tout appel. Conserver classification, vérification des preuves, citations et abstention. Éviter les doubles envois lors des relances Streamlit.
3. Pour « Et en SG ? », reprendre uniquement le sujet utile des derniers échanges de la session. Si la référence est ambiguë, demander une précision. Ne jamais joindre automatiquement profil, tests, rendez-vous ou historique intégral. Afficher les sources sous chaque réponse, avec aperçu technique facultatif.
4. Si un extrait privé est proposé, suspendre l’envoi avant transmission et offrir « Exclure ces extraits » ou l’accord ciblé. Au changement de fournisseur, revenir au mode local et isoler la conversation précédente. Effacer le contexte lié à un document retiré. La préparation des rendez-vous conserve son action dédiée.

## E · Couverture documentaire

Voir le [registre Ameli](AMELI_V2_2.md). Viser l’exhaustivité des références pertinentes recensées. Séparer référencement, droit d’usage et aptitude à justifier une réponse. Conserver les autres institutions et comparer sur le même jeu de questions avant et après.

## F · Rappels et suggestions

[Décision et conditions de déploiement](NOTIFICATIONS_V2_2.md) · rappels intégrés plus courriel facultatif pour les rendez-vous saisis. Choix de l’horaire, du fuseau, du délai et des heures de silence. Suggestions de préparation séparées et désactivées par défaut. Préférer un contenu neutre tel que « Vous avez un rappel dans votre espace ». Aucun résultat de test, type de parcours ou détail médical sur l’écran verrouillé ou dans le courriel.

La [mise en veille de Streamlit Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) et la conservation du profil dans le navigateur empêchent de compter sur la session pour un envoi à heure fixe. Un rappel externe exige un service planifié indépendant. Transmettre uniquement une référence opaque, une échéance, le canal et une destination vérifiée. Prévoir contrôle d’accès, consentement par canal, dédoublonnage, expiration, désabonnement et suppression distante. Une restauration ou un import ne réactive aucun abonnement. Prévoir une révocation même après perte du stockage local.

Pour le push, vérifier d’abord la maîtrise de l’origine, du service worker, des permissions et des abonnements sur ordinateur et mobile. Si le courriel est retenu seul, inscrire le push au suivi ultérieur. Sans service externe, afficher clairement que les rappels intégrés nécessitent l’ouverture de l’application. Ne pas déclarer le canal externe livré dans ce cas.

## G · Nettoyage et harmonisation avant publication

1. Inventorier code actif, documentation, laboratoires, prototypes, ressources graphiques, données et fichiers générés. Pour chaque doublon, conserver une source de référence et vérifier les usages, liens, licences et chemins de déploiement avant retrait. Préserver les preuves historiques utiles et les migrations.
2. Harmoniser noms de fichiers, conventions de code, commandes, navigation du README, guides et numéros de version. Distinguer documents locaux et publics. Vérifier les exclusions Git et l’absence de secrets ou de données personnelles dans les livrables.
3. Isoler les changements de rangement des changements fonctionnels. Rejouer installation propre, suite complète, commandes documentées, liens et démarrage Streamlit avant publication.
4. Refaire le bilan Git ci-dessous. Séparer suppression locale et distante et conserver les tags de publication. Toute suppression reste une décision du porteur.

### Inventaire Git au 17 décembre 2026

Avant nettoyage, les 18 branches existaient en local et à distance. Au contrôle du lot A, seule `v2-2` a un commit local d’avance. Conserver `main`, `v2-2` et `v2-fournisseur-openai` (un commit hors de main à examiner au lot C). Les 15 branches suivantes sont entièrement incluses dans `main` et dans le tag `v2.1.0`.

- Anciennes branches de travail : `atelier`, `v2-chat-natif`, `v2-corpus-sa-sg`, `v2-cycle`, `v2-modeles-groq`, `v2-navigation`, `v2-organisation`, `v2-readme`, `v2-reprise-parcours`, `v2-sources-assistant`, `v2-1-accueil`, `v2-1-assistant`, `v2-1-evolution`.
- Branches de regroupement : `v2` et `v2-1`. Les tags restent les références des versions publiées.

Commencer par les branches locales après actualisation et contrôle d’ascendance. Avant toute suppression distante, revérifier les têtes, protections, usages externes et demandes de fusion. La [liste publique GitHub](https://github.com/learn-moore/NurtureAI/pulls) affiche zéro demande ouverte. Le contrôle sans suppression du script local a validé les 15 têtes. Nettoyage effectué par le porteur. Les références locales et de suivi restantes sont main, v2-2 et v2-fournisseur-openai.

## Décisions avant développement

Valider le premier lot et la présentation des observations LH, l’intégration graphique dès la V2.2, le mode direct avec protection des documents privés, le périmètre Ameli et le canal externe. Avant tout essai réel, définir le budget, les destinataires autorisés et les données fictives. Conserver au suivi les réserves cliniques et de réutilisation des comparatifs V2.1 ainsi que le risque d’actualisation avant fin de sauvegarde.
