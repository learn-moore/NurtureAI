# NurtureAI V2.2 · Cadrage stratégique proposé

17 décembre 2026 · Base stable [V2.1.0](https://github.com/learn-moore/NurtureAI/releases/tag/v2.1.0) · [Recette](RECETTE_V2_2.md)

**Objectif.** Permettre de corriger un repère de conception avec une observation, de poursuivre une conversation sans confirmation répétitive et de choisir comment recevoir des rappels. L’identité visuelle accompagne ces usages dès la V2.2. Une seule publication est envisagée après validation des lots. Les arbitrages ci-dessous restent ouverts.

## Kanban et ordre de livraison

| Lot | État au cadrage | Résultat attendu | Recette |
| --- | --- | --- | --- |
| A · Tests d’ovulation | Premier développement proposé | Observation, repère ajusté, graphique et sauvegarde | A1–A4 |
| B · Identité | Kit récupéré, intégration à valider | Accueil, navigation, chat puis autres écrans | B1–B2 |
| C · Fournisseurs | Prototype OpenAI à réexaminer | Groq, OpenAI, Anthropic et Google Gemini dans un réglage commun | C1–C3 |
| D · Conversation | Dépend de C | Envoi direct, relances et maîtrise des données transmises | D1–D4 |
| E · Ameli | Registre amorcé | Inventaire délimité, sources admissibles et évaluation comparative | E1–E3 |
| F · Notifications | Canal et hébergement à arbitrer dès le départ | Rappels locaux et premier canal externe opérationnel | F1–F4 |
| G · Publication | Recette préparée | Migration, régression, documentation, CI et démo | G1–G3 |

Conserver une seule matrice de recette. Commencer en parallèle du lot A l’inventaire documentaire et le choix d’hébergement des rappels. Aucune campagne supplémentaire sans défaut à reproduire.

## A · Observation et estimation

Dans **Mon suivi → Conception**, ajouter « Enregistrer un test » à côté du graphique. Saisie courte de la date, de l’heure facultative et du résultat LH urinaire positif, négatif, invalide ou incertain. Lister les tests par cycle avec modification et suppression. Permettre plusieurs tests le même jour. Distinguer une répétition réelle d’un double enregistrement. Ne pas interpréter une photo, une intensité de bande ou une mesure hormonale différente.

- Conserver le calcul initial de `nurtureai/suivi/calculs.py` et le simulateur indépendant. Afficher le repère calendrier et l’observation sur deux lignes légendées. Sans observation pertinente, le résultat V2.1 reste inchangé.
- Un premier positif du cycle signale une hausse de LH. La [FDA](https://www.fda.gov/medical-devices/home-use-tests/ovulation-urine-test) indique un décalage habituel d’environ un à un jour et demi entre la hausse et l’ovulation. Le moment du test ne date pas le début de la hausse. Proposition à relire avant activation numérique : mettre en évidence une ovulation possible à proximité du positif, avec un intervalle indicatif et une explication. Éviter une heure précise, une ovulation confirmée ou une fenêtre contraceptive. Ne pas réduire automatiquement la période fertile.
- Des positifs consécutifs ne décalent pas le repère chaque jour. En présence de plusieurs épisodes distincts ou de discordance importante, afficher les observations et l’incertitude sans imposer une nouvelle date. Un négatif ne supprime aucun jour fertile. Fixer la règle de regroupement et les bornes sur source relue avant de coder le calcul. Recalculer après correction, suppression ou changement de cycle.
- Rattacher les événements au parcours et au cycle. Prévoir un export versionné compatible en lecture avec le schéma 4 et les versions déjà acceptées. Exclure les tests des requêtes IA et notifications par défaut. Ne pas modifier le parcours grossesse ou les archives lors d’un nouveau cycle.

## B · Identité

Suivre la [planche et le plan d’intégration](IDENTITE_V2_2.md). Valider d’abord les deux accueils et le chat. La reprise du kit complet n’implique pas l’affichage simultané de toutes ses variantes.

## C · Quatre fournisseurs

Remplacer « Clé Groq » par « Fournisseurs IA ». Un fournisseur actif, quatre clés personnelles indépendantes et masquées. Vérifier la clé à la saisie et distinguer accès refusé, quota, indisponibilité et modèle incompatible. Session par défaut, retrait individuel ou global. Ne pas étendre silencieusement la mémorisation locale. Aucune clé dans les exports, journaux, messages ou dépôts.

Examiner le prototype OpenAI `7a60624` avant réemploi. Isoler les adaptateurs derrière un contrat commun pour intention, génération, audit et préparation de rendez-vous. Valider chaque modèle sur ce contrat avec délais, coût et erreurs maîtrisés. Garder les contrôles de citations et les urgences locales communs. Aucun transfert automatique vers un autre fournisseur. Sans clé, conserver le suivi et la recherche locale.

## D · Conversation

1. Afficher le fournisseur, le mode d’envoi et « Nouvelle conversation » près de la saisie. Au premier usage, expliquer les données transmises et proposer le choix entre aperçu local et envoi direct pour cette session. Rendre ce choix réversible.
2. En mode direct, Entrée ou la flèche envoie le message sans second bouton. Traiter les urgences explicites localement avant tout appel. Conserver classification, vérification des preuves, citations et abstention. Éviter les doubles envois lors des relances Streamlit.
3. Pour « Et en SG ? », reprendre uniquement le sujet utile des derniers échanges de la session. Si la référence est ambiguë, demander une précision. Ne jamais joindre automatiquement profil, tests, rendez-vous ou historique intégral. Afficher les sources sous chaque réponse, avec aperçu technique facultatif.
4. Si un extrait privé est proposé, suspendre l’envoi avant transmission et offrir « Exclure ces extraits » ou l’accord ciblé. Au changement de fournisseur, revenir au mode local et isoler la conversation précédente. Effacer le contexte lié à un document retiré. La préparation des rendez-vous conserve son action dédiée.

## E · Couverture documentaire

Voir le [registre Ameli](AMELI_V2_2.md). Viser l’exhaustivité des références pertinentes recensées. Séparer référencement, droit d’usage et aptitude à justifier une réponse. Conserver les autres institutions et comparer sur le même jeu de questions avant et après.

## F · Rappels et suggestions

Proposition de départ : rappels intégrés plus courriel facultatif pour les rendez-vous saisis. Choix de l’horaire, du fuseau, du délai et des heures de silence. Suggestions de préparation séparées et désactivées par défaut. Préférer un contenu neutre tel que « Vous avez un rappel dans votre espace ». Aucun résultat de test, type de parcours ou détail médical sur l’écran verrouillé ou dans le courriel.

La [mise en veille de Streamlit Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) et la conservation du profil dans le navigateur empêchent de compter sur la session pour un envoi à heure fixe. Un rappel externe exige un service planifié indépendant. Transmettre uniquement une référence opaque, une échéance, le canal et une destination vérifiée. Prévoir contrôle d’accès, consentement par canal, dédoublonnage, expiration, désabonnement et suppression distante. Une restauration ou un import ne réactive aucun abonnement. Prévoir une révocation même après perte du stockage local.

Pour le push, vérifier d’abord la maîtrise de l’origine, du service worker, des permissions et des abonnements sur ordinateur et mobile. Si le courriel est retenu seul, inscrire le push au suivi ultérieur. Sans service externe, afficher clairement que les rappels intégrés nécessitent l’ouverture de l’application. Ne pas déclarer le canal externe livré dans ce cas.

## Décisions avant développement

Valider le premier lot et la présentation des observations LH, l’intégration graphique dès la V2.2, le mode direct avec protection des documents privés, le périmètre Ameli et le canal externe. Avant tout essai réel, définir le budget, les destinataires autorisés et les données fictives. Conserver au suivi les réserves cliniques et de réutilisation des comparatifs V2.1 ainsi que le risque d’actualisation avant fin de sauvegarde.
