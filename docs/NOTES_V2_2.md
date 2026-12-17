# NurtureAI v2.2.0 · Suivi LH, assistant conversationnel et rappels

La V2.2 permet de consigner ses tests d’ovulation, de choisir son fournisseur IA et de préparer ses rendez-vous avec des rappels intégrés. Le suivi reste accessible sans clé API.

[Découvrir la démo](https://nurture-ai.streamlit.app) · [Lire le guide](https://github.com/learn-moore/NurtureAI/blob/v2.2.0/docs/GUIDE_UTILISATEUR.md) · [Comparer avec la V2.1.0](https://github.com/learn-moore/NurtureAI/compare/v2.1.0...v2.2.0)

## Nouveautés

- **Suivi de conception.** Enregistrez les résultats de vos tests LH et retrouvez-les sur le graphique et le calendrier. Les observations complètent les repères sans déplacer automatiquement les estimations d’ovulation.
- **Navigation.** L’accueil met en avant le parcours actif. Les écrans partagent une identité visuelle commune et les outils de simulation restent accessibles séparément.
- **Fournisseurs IA.** Choisissez Groq (GroqCloud), OpenAI (ChatGPT), Anthropic (Claude) ou Google (Gemini). Chaque service dispose de sa propre clé. Le panneau affiche les quotas communiqués par le fournisseur.
- **Conversation.** L’aperçu local reste le mode par défaut. Activez l’envoi direct pour la session et posez des questions de relance sur sept thèmes. Les extraits privés exigent toujours un accord spécifique. Changer de fournisseur efface le fil et rétablit le mode local.
- **Sources.** Le corpus passe de 40 à 47 passages avec sept synthèses sur les démarches en France. Des liens vers ameli.fr complètent les références institutionnelles.
- **Notifications.** Choisissez le délai, l’heure, le fuseau et les heures de silence. Activez séparément les suggestions de préparation de vos rendez-vous.

## Données et compatibilité

Conservez une copie privée de votre ancien export avant la mise à niveau. La V2.2 lit les exports précédents. Les profils avec tests LH utilisent le schéma 5. Gardez votre fichier V2.1 pour un éventuel retour à cette version. Les clés API, documents privés de session, conversations et abonnements sont exclus de l’export.

## Validation et limites

Les 1 648 tests locaux ont réussi. Sur 191 questions de recherche documentaire, les 174 classements historiques sont restés identiques et les 14 nouvelles questions ciblées ont retrouvé leurs passages attendus. Trois cas supplémentaires évaluent les limites de couverture. Ces mesures concernent la recherche documentaire.

La recette hébergée a confirmé la persistance du journal LH, la lecture des six formats et la disparition des extraits privés après actualisation. Les appels IA et le transport SMTP ont été simulés pour cette recette. L’accès aux modèles et les coûts dépendent du compte API. Les rappels intégrés nécessitent une session ouverte. La démo ne propose ni courriel programmé ni notification push.

[Code source de la version](https://github.com/learn-moore/NurtureAI/tree/v2.2.0) · [CI de la fusion](https://github.com/learn-moore/NurtureAI/actions/runs/50157584256) · [CI du tag](https://github.com/learn-moore/NurtureAI/actions/runs/50159651525)
