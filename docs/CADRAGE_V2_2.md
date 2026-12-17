# NurtureAI V2.2 · Cadrage stratégique

**Clôture du 17 décembre 2026** · [v2.2.0](https://github.com/learn-moore/NurtureAI/tree/v2.2.0) · [Recette](RECETTE_V2_2.md) · [Notes GitHub](NOTES_V2_2.md)

Les sept lots ont été intégrés dans une version unique sur `main`. Les reports ci-dessous délimitent le périmètre validé. La [release GitHub](https://github.com/learn-moore/NurtureAI/releases/tag/v2.2.0) est publiée. [Bilan et suites proposées](BILAN_V2_2.md)

## Kanban de clôture

| Lot | État | Périmètre livré et suites | Recette |
| --- | --- | --- | --- |
| A · Tests d’ovulation | Clos | Journal LH, conservation après actualisation et export de schéma 5 vérifiés sur la démo | A1–A8 |
| B · Identité | Clos | Kit intégré. Compléter les contrôles d’accessibilité et sur téléphones physiques | B1–B2 |
| C · Fournisseurs | Clos avec réserve | Quatre interfaces et adaptateurs simulés. Qualification sur comptes réels à poursuivre | C1–C3 |
| D · Conversation | Clos avec réserve | Envoi direct et relances testés en simulation. Isolation des documents vérifiée sur la démo | D1–D4 |
| E · Ameli | Clos sur le périmètre recensé | 47 passages et 191 questions. Inventaire exhaustif et abstentions réelles à poursuivre | E1–E3 |
| F · Notifications | Clos sur le canal intégré | Rappels vérifiés sur la démo. Courriel autonome à qualifier avant activation, push reporté | F1–F4 |
| G · Harmonisation et publication | Clos | Nettoyage, recette locale et hébergée, fusion et tag vérifiés | G1–G5 |

Les sections suivantes conservent les décisions de conception et les critères de chaque lot.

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

### Bilan Git du lot G

Le commit `475aaa5` de `v2-2` est intégré dans [la fusion ac08f2a](https://github.com/learn-moore/NurtureAI/commit/ac08f2a1f1f8a12a52e6364f352dab28ca9105c3), issue de `main` à `bca8be6`. Le tag annoté [v2.2.0](https://github.com/learn-moore/NurtureAI/tree/v2.2.0) cible cette fusion. [CI de fusion](https://github.com/learn-moore/NurtureAI/actions/runs/50157584256) et [CI du tag](https://github.com/learn-moore/NurtureAI/actions/runs/50159651525) réussies.

Conserver les tags historiques. La branche `v2-2` est fusionnée. Le prototype `v2-fournisseur-openai` conserve un commit distinct adapté au lot C. Aucune branche supprimée à la clôture. Recontrôler usages et protections avant tout retrait.
