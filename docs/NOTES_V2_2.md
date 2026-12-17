# NurtureAI V2.2 · Notes de publication proposées

**Candidat en recette.** La version publiée reste identifiée par son tag. [Guide](GUIDE_UTILISATEUR.md) · [Recette](RECETTE_V2_2.md) · [Cadrage et kanban](CADRAGE_V2_2.md)

## Nouveautés

- **Conception.** Journal des tests LH, conservation dans le profil et affichage sur le graphique et le calendrier. Une observation positive ne confirme pas une ovulation et ne déplace pas automatiquement les estimations. [Règles documentaires](TESTS_LH_V2_2.md)
- **Navigation.** Identité visuelle commune, accueil adapté au parcours actif, outils de simulation et accès aux données harmonisés. [Ressources](IDENTITE_V2_2.md)
- **Fournisseurs IA.** Sélection entre Groq (GroqCloud), OpenAI (ChatGPT), Anthropic (Claude) et Google (Gemini). Clés personnelles indépendantes et retrait individuel ou global. Les appels API peuvent être facturés. Un abonnement à une interface de chat ne garantit pas de crédits API.
- **Conversation.** Aperçu local par défaut, envoi direct facultatif et relances sur sept thèmes. Les extraits privés exigent un accord spécifique. Changer de fournisseur efface le fil et rétablit le mode local.
- **Documentation de l’assistant.** 47 passages, dont sept nouvelles synthèses sur les démarches en France. Le [registre Ameli](AMELI_V2_2.md) précise les sources retenues et les limites de réutilisation.
- **Notifications.** Rappels et suggestions en session. Le [service de courriel](NOTIFICATIONS_V2_2.md) nécessite une instance équipée, un disque persistant et une tâche indépendante. Courriels indisponibles sur la démo et push reporté.

## Mise à niveau

Avant le changement de version, exporter le profil depuis **Mes données** et conserver cet export en lieu privé. La V2.2 lit les anciens exports. Les tests LH nécessitent le schéma 5. Conserver séparément le fichier antérieur pour un retour à la V2.1. Les clés personnelles, les documents de session, les conversations et les abonnements ne font pas partie de cet export.

## Avant diffusion

Identifier la révision testée, contrôler sa CI, puis le déploiement depuis main. Rejouer les scénarios hébergés, consigner les réserves et vérifier l’absence de clé serveur partagée. Ne créer le tag v2.2.0 qu’après validation du commit déployé. Contrôler ensuite le tag distant et sa CI. Ne pas publier ce paragraphe de préparation dans les notes GitHub.
