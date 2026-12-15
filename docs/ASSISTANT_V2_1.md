# Assistant documentaire de NurtureAI

![Flux de la question à la réponse avec les arrêts locaux, les appels Groq et l’audit prévu au lot A](assistant.svg)

Le bleu désigne le traitement par l’application Streamlit. Le vert indique les appels à Groq déjà présents. Les cadres roses montrent les sorties de sécurité. Le tracé en pointillés décrit le contrôle supplémentaire prévu au lot A. [Agrandir le schéma](assistant.svg) · [Source Graphviz](assistant.dot) · [Guide utilisateur](GUIDE_UTILISATEUR.md)

## Fonctionnement sur la branche V2.1

1. Le chat limite la saisie à 2 000 caractères. Une saisie vide est refusée. Une urgence explicitement déclarée déclenche un message local avant la recherche et sans appel externe.
2. La génération augmentée par recherche documentaire (RAG) commence dans l’application. Elle recherche dans les passages autorisés, les classe, les filtre et limite le contexte. Sans extrait utilisable, elle s’arrête. « Local » désigne ici le serveur de l’application, qui peut être hébergé.
3. L’utilisateur relit la question et les extraits. Son profil n’est pas automatiquement joint. Ce qu’il saisit fait partie du message. L’accord porte sur cet aperçu. Un changement de question ou de modèle demande un nouvel aperçu. La clé personnelle est vérifiée séparément lors de sa saisie. Les appels utilisent la clé disponible et respectent les pauses de quota.
4. Après accord, Groq classe la question. Une urgence détectée à ce stade reçoit le message de sécurité. Une demande personnelle ou hors cadre ne déclenche pas la génération documentaire. Une classification invalide ou indisponible arrête le traitement.
5. Pour une intention admise, le générateur reçoit la question et les passages présentés. La consigne souple autorise une réponse partielle. L’application contrôle la sortie et vérifie que les références citées appartiennent aux passages fournis. Une référence connue ne garantit pas la fidélité de chaque affirmation. Une panne ou un refus empêche la restitution d’une réponse non vérifiée.

## Ce que le lot A doit ajouter

La génération structurée doit associer chaque affirmation aux phrases qui la justifient et distinguer les demandes sans preuve. Le contrôle local vérifiera la structure et les identifiants. Un seul audit groupé recevra ensuite la question d’origine, les affirmations et leurs preuves pour examiner à la fois la fidélité et les omissions. L’aperçu devra informer de ce traitement avant l’accord. Aucun envoi automatique après épuisement du quota.

Les citations finales devront correspondre aux seules affirmations retenues. Une question sur un numéro et des horaires ne pourra être déclarée complète si seul le numéro est fourni. Si la question porte sur une relation entre deux éléments, leur présence séparée ne suffira pas à l’établir. Une absence de preuve ne permettra pas de conclure à la négative.

[Recette V2.1](RECETTE_V2_1.md) · [Interface actuelle](../nurtureai/interface/assistant.py) · [Coordination](../nurtureai/assistant/assistant_documentaire.py)
