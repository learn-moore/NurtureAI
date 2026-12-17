# Assistant documentaire de NurtureAI

![Flux de la question à la réponse avec les arrêts locaux, les appels distants et l’audit groupé](assistant.svg)

Le bleu désigne le traitement par l’application Streamlit. Le vert indique les appels autorisés au fournisseur choisi. Les cadres roses montrent les sorties de sécurité. [Agrandir le schéma](assistant.svg) · [Source Graphviz](assistant.dot) · [Guide utilisateur](GUIDE_UTILISATEUR.md)

[Voir le flux technique vertical dans le README](../README.md#architecture-technique-du-rag)

## Évolutions V2.2

Le [chat](../nurtureai/interface/assistant.py) contrôle les urgences avant de résoudre une [relance locale](../nurtureai/assistant/conversation.py). Le dernier échange public vérifié peut fournir un thème prédéfini. Une référence ambiguë demande une précision. La recherche combine le corpus de 47 passages et les extraits privés activés. Les règles de sélection sont décrites dans le [registre Ameli](AMELI_V2_2.md).

Le mode local exige une confirmation par aperçu. Le mode direct autorise le traitement de la nouvelle saisie, sauf si la recherche propose des extraits privés. Les exclure prépare un aperçu public à confirmer. Un changement de fournisseur efface le fil et désactive l’envoi direct.

Les [réglages](../nurtureai/interface/cle_fournisseur.py) associent chaque clé au service choisi. Les [adaptateurs](../nurtureai/assistant/fournisseurs.py) desservent Groq, OpenAI, Anthropic et Gemini. La classification utilise le modèle principal, la génération et l’audit utilisent le modèle sélectionné. Les étapes de contrôle et les limites du nombre d’appels restent communes. [Comparaison et limites de la recette](RECETTE_V2_2.md).

## Fonctionnement sur la branche V2.1

1. Le chat limite la saisie à 2 000 caractères. Une saisie vide est refusée. Une urgence explicitement déclarée déclenche un message local avant la recherche et sans appel externe.
2. La génération augmentée par recherche documentaire (RAG) commence dans l’application. Elle recherche dans les passages autorisés, les classe, les filtre et limite le contexte. Sans extrait utilisable, elle s’arrête. « Local » désigne ici le serveur de l’application, qui peut être hébergé.
3. L’utilisateur relit la question et les extraits. Son profil n’est pas automatiquement joint. Ce qu’il saisit fait partie du message. L’accord porte sur cet aperçu. Un changement de question ou de modèle demande un nouvel aperçu. La clé personnelle est vérifiée séparément lors de sa saisie. Les appels utilisent la clé disponible et respectent les pauses de quota.
4. Après accord, Groq classe la question. Une urgence détectée à ce stade reçoit le message de sécurité. Une demande personnelle ou hors cadre ne déclenche pas la génération documentaire. Une classification invalide ou indisponible arrête le traitement.
5. Pour une demande admise, le générateur reçoit les phrases numérotées affichées. Il propose des affirmations avec leurs preuves et relève les précisions manquantes en reprenant des fragments de la question. Une liste vide conduit à une abstention sans appel supplémentaire. Une référence inconnue ou une structure invalide bloque la réponse.
6. L’audit utilise le modèle de génération sélectionné. Il reçoit la question initiale et chaque affirmation avec ses propres phrases justificatives. Il contrôle la fidélité, les demandes oubliées et les relations entre éléments. Un audit mal formé, incomplet ou dont la couverture contredit les manques peut être repris une seule fois à données identiques. La limite est de quatre appels par envoi. Un rejet valide, une panne ou un quota épuisé ne déclenchent aucune reprise. Si le second contrôle échoue, le brouillon reste masqué.
7. L’application reconstruit les citations à partir des sources retenues. Elle signale une réponse partielle si un fait a été écarté ou si une précision reste sans preuve. Si rien ne peut être retenu, elle s’abstient sans citation. L’audit par le même modèle reste faillible. Le retour facultatif compte les motifs et les thèmes en session, sans transmettre la question.

## Clé utilisée pour les envois

L’assistant et la préparation IA des rendez-vous utilisent le [même réglage](../nurtureai/interface/cle_fournisseur.py). Une clé personnelle active est prioritaire. Sans elle, les envois restent bloqués par défaut, même si le serveur contient déjà `GROQ_API_KEY`. Seul le booléen TOML `GROQ_ALLOW_SERVER_KEY = true` autorise le partage. La démo publique conserve la valeur par défaut. Une clé refusée ne déclenche aucun nouvel essai avec une autre clé.

## Architecture de la recherche et des contrôles

| Étape | Traitement dans la version intégrée | Code |
| --- | --- | --- |
| Recherche | Les termes distinctifs ont plus de poids. Un mot du titre bénéficie d’un coefficient de 1,3. Le filtre retient les scores atteignant au moins 25 % du meilleur score, puis les trois premiers passages. | [Classement lexical](../nurtureai/assistant/recherche_documentaire.py) et [combinaison des sources](../nurtureai/assistant/documents_prives.py) |
| Contexte | Le contexte documentaire JSON est limité à 6 000 caractères avant numérotation des phrases. Un passage trop long interrompt l’ajout. Cette limite ne porte pas sur le message complet. | [Contexte](../nurtureai/assistant/contexte_documentaire.py) et [messages](../nurtureai/assistant/messages_assistant.py) |
| Consentement | Au clic, le serveur reconstitue les messages et contrôle les extraits privés, les modèles et les consignes. Un aperçu périmé est refusé. | [Interface](../nurtureai/interface/assistant.py) |
| Orientation | La classification utilise le modèle fixe. La génération puis l’audit utilisent le modèle choisi. | [Appels Groq](../nurtureai/assistant/assistant_groq.py) et [intentions](../nurtureai/assistant/classification_intentions.py) |
| Contrôle | Les identifiants doivent exister dans les phrases envoyées. Le serveur vérifie les verdicts, la couverture et les fragments manquants, puis associe les sources aux faits retenus. | [Réponse auditée](../nurtureai/assistant/reponse_auditee.py) et [quota](../nurtureai/assistant/quota_groq.py) |

**Exemple de lecture.** Si une question demande la différence entre SA et SG et la date d’adoption de cette convention, un extrait explicatif peut étayer la première partie. Sans preuve pour la date, une réponse partielle doit le signaler. Le score de recherche ne prouve pas qu’un passage répond aux deux demandes.

Les [laboratoires](../laboratoires/README.md) conservent les expériences de découpage en volets. Dans le flux intégré, l’audit porte sur la question originale. Les résultats d’un ancien comparatif ne décrivent pas nécessairement les choix de l’application.

## Documents privés et provenance

Les fichiers sont analysés sur le serveur Streamlit. Les six formats sont lus en mémoire dans un processus de courte durée, sans chemin fourni par l’utilisateur. La bibliothèque et la commande de revue utilisent le même registre dans [extraire_document_corpus.py](../outils/extraire_document_corpus.py). La recherche combine les passages autorisés du corpus commun et les seuls extraits activés dans la session, avant classement et limitation à trois résultats. Un extrait privé peut donc modifier l’ordre des sources proposées.

Les identifiants privés aléatoires permettent de retrouver dans la session le fichier, le paragraphe, la page, le bloc, la diapositive ou la ligne du classeur. La provenance saisie, le nom du fichier et le nom de la feuille restent hors des messages Groq. Le texte d’un extrait peut lui-même contenir des informations identifiantes. Relire le contenu reste indispensable. Les mêmes contrôles de citations et de fidélité s’appliquent aux deux catégories de sources. Ils ne vérifient ni l’auteur ni l’exactitude médicale du document.

Une modification de la sélection annule l’aperçu en cours et retire les échanges utilisant des documents privés. Les extraits ne rejoignent jamais le corpus partagé par ce parcours. Une éventuelle publication exige une revue éditoriale indépendante, avec la provenance et les droits de réutilisation.

### Extraction pour la revue documentaire

Depuis la racine du projet, la commande accepte un fichier local et une URL de provenance facultative. Elle produit du JSON sur la sortie standard. Elle ne modifie aucun corpus et ne contacte pas cette URL. Réserver la commande directe aux documents de confiance.

```bash
.venv/bin/python -m outils.extraire_document_corpus tests/fixtures/document_prive.md
.venv/bin/python -m outils.extraire_document_corpus tests/fixtures/document_prive.xls
```

| Format | Résultat JSON | Repère |
| --- | --- | --- |
| PDF | `pages` | Page physique |
| DOCX | `blocs` | Bloc, section, tableau |
| PPTX | `diapositives` | Diapositive et forme |
| XLSX | `feuilles` | Feuille, visibilité, coordonnées, valeurs et formules |
| XLS | `feuilles` | Feuille, visibilité, coordonnées et valeurs enregistrées |
| Markdown UTF-8 | `blocs` | Numéro du bloc, lignes, hiérarchie des titres, listes et tableaux |

Le Markdown suit CommonMark avec les tableaux à barres verticales. Les listes conservent leur chemin dans `liste`, avec un numéro pour une liste ordonnée et `null` pour une puce. La revue conserve les blocs de code identifiés par leur type. L’application privée les exclut et utilise les titres comme contexte local de classement thématique. Les libellés de liens restent lisibles sans chargement des URL. Les formules des classeurs ne sont jamais exécutées. Le lecteur XLS ne distingue pas toujours un résultat de formule enregistré d’une valeur saisie.

[Recette V2.1](RECETTE_V2_1.md) · [Interface actuelle](../nurtureai/interface/assistant.py) · [Coordination](../nurtureai/assistant/assistant_documentaire.py)


## Mettre à jour le dessin

Modifiez [la source Graphviz](assistant.dot), puis régénérez l’unique SVG depuis la racine. Graphviz est nécessaire uniquement pour cette commande.

```bash
dot -Tsvg docs/assistant.dot -o docs/assistant.svg
```

Le [README](../README.md#assistant-documentaire) et cette page affichent le même fichier.
