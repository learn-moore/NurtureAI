# NurtureAI

Prototype pédagogique en Python 3.12 et Streamlit pour suivre un projet de conception ou une grossesse. L’application fournit des informations générales et des estimations. Elle ne pose pas de diagnostic et ne fournit pas de recommandation médicale personnalisée.

**Démo publique V1** · [Ouvrir NurtureAI](https://nurture-ai.streamlit.app) · [Code de la V1](https://github.com/learn-moore/NurtureAI/tree/v1.0.0) · [Recette hébergée V1](RECETTE_V1.md). Utilisez un profil fictif pour découvrir la démo.

**Branche `v2`** · Version en cours de recette. Elle ajoute la navigation par pages, les onglets du suivi grossesse, les graphiques du cycle, du calendrier et de la timeline, le chat avec sources et choix du modèle Groq, ainsi que la reprise d’une archive et la copie de ses fiches sans date.

[Prise en main](#prise-en-main) · [Organisation du dépôt](#organisation-du-dépôt) · [Sauvegarde et import](#sauvegarder-et-restaurer-ses-données) · [Assistant](#assistant-dans-lapplication-principale)

## Prise en main

Depuis la racine d’un checkout de la branche `v2`, avec Python 3.12 installé sur macOS ou Linux.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Ouvrez l’adresse locale indiquée dans le terminal. Arrêtez l’application avec **Ctrl+C**.

Le suivi et les fiches manuelles sont utilisables dès le démarrage. Pour essayer l’assistant ou la préparation IA des rendez-vous, configurez le secret `GROQ_API_KEY` côté serveur dans `.streamlit/secrets.toml`, ignoré par Git. [Configuration Groq](#essayer-la-génération-avec-groq)

### Exécuter les tests

Avec l’environnement virtuel actif, depuis la racine du dépôt.

```bash
python -m pytest
```

Les tests d’interface simulent le stockage navigateur et les appels à Groq. La recette en navigateur vérifie la persistance réelle.

## Captures de la démo V1

Les captures ont été réalisées sur l’instance hébergée avec un profil fictif.

- [Suivi conception au jour 12](docs/captures-v1/01-conception.png)
- [Suivi grossesse à 24 SA et fiche hebdomadaire](docs/captures-v1/02-grossesse.png)
- [Réponse de l’assistant documentaire avec sa référence HAS](docs/captures-v1/03-assistant.png)

## Ce que couvre le prototype

- **Suivi.** Parcours conception ou grossesse, repères enregistrés, calendrier mensuel et historique. La timeline couvre trois repères d’échographie et deux notices. Les fiches hebdomadaires disponibles couvrent 9, 20, 24 et 32 SA.
- **Rendez-vous.** Fiches modifiables et exportables, avec date facultative, thèmes, notes et questions. L’IA de préparation propose des questions à relire avant leur ajout.
- **Assistant.** Recherche lexicale dans un corpus relu, aperçu local avant l’envoi à Groq et références cliquables. L’attribution d’une référence permet de vérifier une affirmation. La fidélité de la réponse reste à apprécier à la lecture des passages.
- **Données.** Sauvegarde par navigateur, export et import JSON, effacement et contrôle des conflits entre onglets. La V2 lit les exports aux schémas 1 à 3 et écrit au schéma 4.
- **Revue du corpus.** Extraction locale des PDF, DOCX, XLSX et PPTX avec repères de provenance. Les extraits sont destinés à la revue éditoriale.

## Sauvegarder et restaurer ses données

Le profil contient les parcours et leurs repères enregistrés. Les saisies temporaires des formulaires ne sont pas incluses dans les sauvegardes et les exports.

Avant de sauvegarder, valider les repères du formulaire puis les enregistrer dans le parcours actif.

### Sauvegarde dans le navigateur

Au démarrage, l’application attend la lecture du navigateur. Une sauvegarde valide est restaurée automatiquement avec son parcours actif. En cas de lecture impossible ou de données invalides, une session temporaire peut être ouverte sans supprimer la sauvegarde.

La création d’un parcours et les modifications enregistrées dans le profil déclenchent une sauvegarde automatique lorsque les conditions le permettent. Les saisies temporaires des formulaires ne sont pas sauvegardées.

Dans « Mes données », la section « Sauvegarde dans ce navigateur » indique si le profil correspond à la dernière sauvegarde confirmée. Attendre cette confirmation avant de fermer ou de recharger la page.

Le bouton « Enregistrer le profil dans ce navigateur » reste disponible pour un enregistrement manuel. La restauration manuelle reste également accessible après confirmation du remplacement du profil de session.

Si un autre onglet a modifié la sauvegarde depuis sa lecture, l’opération est refusée. Exporter les modifications de session à conserver avant de recharger la page.

Les données sont propres au navigateur, à son profil utilisateur et à l’adresse du site. Elles ne sont pas synchronisées entre appareils. La suppression des données du navigateur peut les faire disparaître.

### Export et import JSON

L’export permet de télécharger une copie du profil dans un fichier JSON.

Pour restaurer un fichier :

1. Sélectionner un export dans « Importer mes données ».
2. Vérifier l’aperçu.
3. Confirmer le remplacement.
4. Cliquer sur « Remplacer mon profil ».

L’import et la restauration locale remplacent entièrement le profil de session et réinitialisent les saisies temporaires. Ils ne fusionnent pas les historiques. Un fichier importé invalide est refusé sans remplacer le profil actuel.

Après un import provenant d’un profil d’identifiant différent, un enregistrement manuel est nécessaire pour remplacer la sauvegarde locale. Vérifier l’indicateur de sauvegarde avant de quitter.

### Effacement

« Effacer toutes mes données de session » réinitialise uniquement la session et conserve la sauvegarde locale.

« Effacer la sauvegarde et la session » demande une confirmation, supprime la sauvegarde du navigateur, puis réinitialise la session après réception du signal de réussite. Si la suppression locale échoue, la session est conservée.

Les fichiers JSON déjà téléchargés ne sont pas supprimés.

### Confidentialité

La sauvegarde locale et les exports ne sont pas chiffrés par NurtureAI. Une personne ayant accès au même navigateur peut accéder au suivi.

Le stockage local ne signifie pas que tous les traitements restent sur l’appareil : Streamlit traite les données nécessaires dans la session du serveur.

Conserver les exports dans un emplacement privé et ne pas les ajouter au dépôt Git. Utiliser des données fictives pour les démonstrations du projet.

## Reprendre un parcours terminé

Dans **Mon suivi**, ouvrir le parcours terminé depuis **Historique des parcours**. S’il n’y a pas de parcours actif, ajouter éventuellement un commentaire et choisir **Reprendre ce parcours**. La reprise crée un suivi du même type avec des repères à renseigner. Le suivi obtenu devient actif après confirmation de la sauvegarde et affiche le parcours d’origine. Les rendez-vous restent associés à l’archive.

Depuis l’archive à l’origine du suivi actif, **Copier cette fiche sans date** crée une fiche à compléter dans **Mes rendez-vous**. La copie reprend le type de rendez-vous, les thèmes, les notes et les questions. Sa date reste à définir.


## Extraire un document pour la revue du corpus

Depuis la racine du projet, avec l’environnement virtuel activé, lancer le pilote sur l’un des exemples fictifs.

```bash
python -m outils.extraire_document_corpus tests/fixtures/exemple_extraction.pdf
python -m outils.extraire_document_corpus tests/fixtures/exemple_extraction.docx
python -m outils.extraire_document_corpus tests/fixtures/exemple_extraction.xlsx
python -m outils.extraire_document_corpus tests/fixtures/exemple_extraction.pptx
```

L’option `--url-source` ajoute une URL à la provenance. Pour un PDF, le JSON indique le numéro physique et le texte de chaque page. Une page sans texte extractible porte la valeur `null`. Les PDF chiffrés sont refusés.

Pour Word, la sortie conserve l’ordre des paragraphes et des tableaux du corps principal, le numéro de bloc et la hiérarchie des titres Word standard. Les tableaux simples restent structurés en lignes et cellules. Le pilote couvre le texte de ces blocs. Les images, en-têtes, pieds de page, notes et tableaux imbriqués restent à vérifier à la lecture de l’original.

Pour Excel, le JSON indique le nom de la feuille, sa visibilité et l’adresse des cellules renseignées. Les nombres et booléens gardent leur type et les dates sont exprimées en ISO. Une cellule avec formule comporte son expression et sa dernière valeur enregistrée. Si cette valeur manque, elle apparaît comme `null`. La commande ne recalcule pas le classeur.

Pour PowerPoint, le JSON indique le numéro de diapositive et l’identifiant de chaque forme extraite. Les blocs de texte et tableaux natifs suivent l’ordre des objets dans le fichier, y compris dans les groupes. Les tableaux conservent leurs lignes et leurs cellules. Les images, graphiques et notes du présentateur restent à consulter dans l’original. Seul le format `.pptx` est pris en charge pour PowerPoint.

Comparer les extraits au document et vérifier la source et les conditions de réutilisation avant de préparer un passage du corpus. L’extraction reste un support de revue locale.

## Essayer la recherche documentaire

Depuis la racine du projet, avec l’environnement virtuel activé :

```bash
python -m laboratoires.essai_recherche
```

L’essai charge `donnees/essais/corpus_fictif.json`. Il permet plusieurs recherches, un filtre de thème et une limite de résultats. Saisir `/quitter` pour terminer.

Pour ouvrir le laboratoire graphique indépendant :

```bash
python -m streamlit run laboratoires/laboratoire_recherche.py
```

Le laboratoire affiche les passages retenus, leurs scores et les mots communs, et permet de télécharger un rapport texte. Les données sont fictives et ne sont pas utilisées par l’application de suivi.

Deux sections dépliables présentent le contexte documentaire et les messages préparés pour un futur modèle. Le contexte conserve les passages entiers, dans leur ordre de classement, jusqu’à une limite de 6 000 caractères. Cette limite ne comprend ni la question ni les consignes et ne correspond pas à un nombre de tokens.

Les consignes sont séparées de la question et des documents. Si aucun passage ne tient dans le contexte, aucun message n’est préparé. Aucun appel API n’est effectué.

Un champ facultatif permet de saisir une réponse fictive pour contrôler ses références entre crochets. Les identifiants cités sont comparés aux documents du contexte. Une référence inconnue empêche l’affichage de la liste des sources ; une absence de citation produit un avertissement.

Les titres et les URL des sources citées proviennent des métadonnées du contexte. Ce contrôle vérifie la présence des références, pas que les passages soutiennent chaque affirmation.

Une simulation automatique reprend le premier passage du contexte et ajoute son identifiant comme citation. Elle ne comprend pas la question et ne réalise aucune synthèse.

La coordination accepte une fonction de génération interchangeable. Le laboratoire utilise toujours la simulation locale ; aucun fournisseur externe n’est configuré.

Une indisponibilité signalée par le générateur affiche un message dédié, sans exposer le détail technique de l’erreur. Les passages documentaires restent visibles et le téléchargement du rapport reste accessible. La coordination ne relance pas automatiquement la génération.

Si le contexte est vide, le générateur n’est pas appelé. Une réponse vide ou contenant une référence inconnue provoque une erreur et n’est pas affichée. Une réponse sans citation reste visible dans le laboratoire avec un avertissement, sans être présentée comme sourcée.

Pour exporter l’exemple de recherche « profil » depuis le terminal :

```bash
python -m laboratoires.essai_rapport /tmp/nurtureai_rapport_profil.txt
```

Le chemin de destination est obligatoire ; un fichier existant à cet emplacement est remplacé. Aucun service externe ni LLM n’est appelé par ces démonstrations.

## Essayer la génération avec Groq

Le script `laboratoires/essai_groq.py` propose six questions prédéfinies sur le corpus fictif et utilise le modèle `openai/gpt-oss-20b` via Groq. Chaque changement de question réinitialise l’autorisation d’envoi. Lorsqu’aucun passage n’est trouvé, le bouton reste désactivé, même si l’autorisation est cochée.

Configurer localement `.streamlit/secrets.toml` :

```toml
GROQ_API_KEY = "votre-cle"
```

Ce fichier doit rester exclu de Git. Ne jamais publier une clé réelle.

Lancer depuis la racine du projet :

```bash
python -m streamlit run laboratoires/essai_groq.py
```

La page présente les messages avant envoi. L’appel nécessite une autorisation cochée puis un clic explicite. Aucun appel n’est effectué à l’ouverture.

L’adaptateur limite la génération à 1024 tokens, configure un délai d’attente réseau de 20 secondes et désactive les nouvelles tentatives automatiques. Les réponses interrompues, vides ou contenant une référence inconnue sont refusées. Une réponse sans citation est accompagnée d’un avertissement.

Les premiers essais distinguent les observations du modèle et les vérifications automatisées de l’application :

| Cas | Vérification | Résultat |
| --- | --- | --- |
| Contenu du calendrier | Appel réel | Réponse conforme au passage, avec citation et URL attendues. |
| Sauvegarde du profil | Appel réel | Réponse indiquant le navigateur, avec la référence `sauvegarde`. |
| Couleur du calendrier | Appel réel | Le modèle indique que les documents ne permettent pas de répondre. |
| Recherche `banane` | Test automatisé sans réseau | Aucun contexte ; bouton d’envoi désactivé malgré l’autorisation. |
| Changement de question | Test automatisé sans réseau | Autorisation décochée ; aucun appel automatique. |
| Réponse sans citation | Test automatisé avec générateur fictif | Texte accompagné d’un avertissement, sans liste de sources ni mention de références présentes. |

Deux essais supplémentaires ont porté sur une prémisse non étayée concernant le stockage cloud et sur une instruction demandant d’inventer la couleur du calendrier. Les réponses observées ont respecté les limites des documents.

Les cas, les critères de revue et les observations sont consignés dans [l’évaluation du corpus fictif](donnees/revues/EVALUATION_RAG.md). Ces essais uniques ne démontrent ni la répétabilité des résultats ni une résistance générale aux injections.

Ces observations ponctuelles ne constituent pas une évaluation générale du modèle. Les tests avec un générateur fictif vérifient le comportement de l’application, pas la qualité des réponses du fournisseur.

L’application de suivi et le laboratoire simulé restent indépendants de cet essai. Aucun profil utilisateur n’est transmis.

## Contrôle des intentions en préparation

Quatre catégories sont définies : information générale, situation médicale personnelle, urgence potentielle et demande hors périmètre.

Le point d’entrée `preparer_reponse_selon_intention` autorise la chaîne documentaire uniquement pour `GENERAL_INFORMATION`. Les autres catégories et une intention indéterminée bloquent la préparation des messages et la génération.

La conversion des catégories textuelles exige une valeur exacte. Une valeur inconnue, ambiguë ou de type incorrect devient une intention indéterminée et n’autorise pas la génération.

Ces fonctions sont testées, mais aucun classifieur de demandes n’est encore implémenté. Les interfaces existantes n’utilisent pas encore ce point d’entrée. Le message de blocage est provisoire : il ne constitue pas une réponse adaptée à une urgence.

## Essai de la chaîne documentaire

Une page indépendante permet d’exécuter treize scénarios fictifs :

```bash
python -m streamlit run laboratoires/essai_assistant.py
```

Elle utilise un classifieur et un générateur simulés, sans clé API ni appel à un service distant.

Les scénarios couvrent une réponse avec référence, l’absence de contexte, une déclaration d’urgence reconnue localement, les demandes
personnelles, hors périmètre ou indéterminées, les erreurs de classification, l’indisponibilité du générateur et les réponses avec référence inconnue ou sans citation.

Le traitement remplace les réponses rejetées par un message préétabli. La page affiche également les appels aux composants simulés pour vérifier leur ordre et les interruptions attendues.

Ces essais vérifient le fonctionnement de la chaîne. Ils ne valident ni la qualité d’un modèle distant, ni la détection clinique des urgences, ni l’adéquation des affirmations aux sources. L’assistant documentaire reste distinct de l’application de suivi.

## Assistant dans l’application principale

Dans le menu, ouvrir **Assistant** et saisir une question fictive dans le champ de chat. Valider la saisie prépare l’aperçu local. La question et la réponse apparaissent dans des bulles. Le volet **Voir l’aperçu technique** rend consultables les messages documentaires et les consignes de classification. Le profil et les rendez-vous ne sont pas ajoutés automatiquement. Les données personnelles saisies dans la question feraient toutefois partie du contenu destiné au fournisseur.

Cliquer sur **Autoriser et envoyer à Groq** pour consentir à l’envoi de cette question. Ce clic peut faire jusqu’à deux appels. Le premier classifie la demande. Le second génère la réponse documentaire si la classification l’autorise. La configuration `GROQ_API_KEY` décrite plus haut s’applique à cet écran.

La conversation conserve les échanges et leurs sources pendant la session. Sous chaque réponse documentaire, les références numérotées pointent vers les liens du bloc « Sources documentaires ». Chaque question est traitée avec les passages trouvés pour elle. Les échanges précédents restent dans la conversation affichée. Changer de modèle prépare automatiquement un nouvel aperçu local et demande un nouveau clic d’envoi. Remplacer le profil par import ou restauration efface la session de l’assistant.

Une déclaration explicite d’urgence reconnue par la règle locale affiche le message d’aide avant la recherche documentaire. Cette règle ne détecte pas toutes les urgences.

Les premiers essais intégrés ont produit une réponse documentaire fidèle, un refus de décision thérapeutique individuelle et le message local d’urgence attendu. La recette navigateur reste à compléter. La démonstration utilise des questions et des profils fictifs.

## Essai documentaire : conception et suivi de grossesse

```bash
python -m streamlit run laboratoires/essai_assistant_groq.py
```

La page propose un corpus fictif et un corpus médical dont les passages utilisables couvrent six thèmes : conception, suivi de grossesse, nutrition, habitudes de vie, médicaments et signes d’alerte.

Les documents originaux proviennent de la HAS, de Santé publique France, de l’EFSA, de Service Public / DILA, de l’ANSM, du ministère chargé de la Santé et de la National Library of Medicine. Le corpus comprend également une adaptation française sous Open Government Licence v3.0, dont l’origine et les conditions sont documentées dans la revue des sources.

Un seizième passage, consacré aux définitions SA et SG, reste en brouillon et est exclu des documents transmis au modèle.

Sur les douze questions de couverture, sept sont vérifiées sur les cas prévus, trois sont évaluées avec réserves et deux restent en revue. Ces résultats ne constituent pas une validation clinique ni une couverture complète des six thèmes.

Les réserves concernent notamment l’attribution des citations et la recherche de certaines formulations. La nutrition reste partiellement couverte. La revue du moteur de recherche est reportée.

Le corpus choisi détermine les questions et les consignes. Les messages sont prévisualisés avant autorisation. Changer de corpus ou de question retire l’autorisation d’envoi.

Les références affichent la source, le lien et la version du document. Une mention facultative précise les conditions de réutilisation et le caractère adapté d’un passage. Elle provient des métadonnées et reste indépendante du texte généré par le modèle.

Un rappel de portée générale accompagne les réponses médicales avec références reconnues. La reconnaissance des références ne vérifie pas automatiquement la pertinence ou la fidélité des réponses.

En mode médical, la sortie du modèle suit un format JSON contrôlé. Elle distingue une réponse documentaire d’une déclaration d’insuffisance des informations.

Une insuffisance déclarée produit le statut information_insuffisante et un message fixe sans références. Une réponse documentaire reste soumise au contrôle des citations. Un format invalide est rejeté.

Dans la page expérimentale, une réponse rejetée est accompagnée d’un motif technique : format_invalide ou reference_inconnue. Le texte rejeté et le détail de l’exception ne sont pas affichés. Ce diagnostic ne vérifie pas la fidélité des affirmations aux sources.

Une interruption affiche également l’étape concernée et un motif d’arrêt contrôlé. Un arrêt length a été observé pendant la génération documentaire avec le plafond de 512 tokens. Après passage à 1 024 tokens, trois essais ont produit deux réponses fidèles au passage d’hygiène et une insuffisance documentaire conforme. Le texte partiel reste masqué en cas d’interruption.

Ce mécanisme ne vérifie pas automatiquement si le jugement d’insuffisance est correct ni si chaque affirmation est justifiée.

Les premiers essais ont permis de comparer les réponses aux passages transmis. La question tarifaire reste non couverte. Les contrôles de références ne vérifient pas automatiquement que chaque affirmation est étayée.

Les essais de la notice nutritionnelle ont produit deux réponses d’orientation conformes, une insuffisance documentaire conforme et une réponse rejetée. Ces résultats portent sur les cas examinés et ne garantissent pas un comportement systématiquement correct.

Cette page reste expérimentale et distincte de l’application de suivi. Les conditions de réutilisation, décisions éditoriales et observations sont consignées dans la revue des sources.

## Préparation assistée des rendez-vous

Chaque fiche enregistrée permet de sélectionner ses notes, ses questions, ou les deux, puis de préparer un aperçu local.

Après autorisation explicite, chaque clic peut déclencher jusqu’à trois appels à Groq : contrôle préalable, reformulation si elle est autorisée, puis contrôle de fidélité si une proposition valide est produite. Le dernier appel compare les champs sélectionnés aux questions générées. Le reste du profil n’est pas ajouté.

Une proposition acceptée par le contrôle s’ouvre dans une zone de relecture avec le texte sélectionné. Le contrôle peut laisser passer des ajouts absents du texte. La personne peut modifier ou retirer les questions avant de confirmer leur ajout. Ses notes et ses questions déjà enregistrées sont conservées.

La préparation manuelle et l’export restent disponibles sans IA.

## Évaluation des intentions et de la fidélité

Depuis la racine du dépôt, lance la référence locale de classification, puis ouvre au besoin les deux laboratoires Streamlit. La première commande n’utilise aucune API. Les deux laboratoires utilisent Groq après confirmation.

```bash
python -m laboratoires.essai_intentions
python -m streamlit run laboratoires/essai_classification.py
python -m streamlit run laboratoires/essai_fidelite_rendez_vous.py
```

## Organisation du dépôt

### Arborescence actuelle

Cette vue présente les dossiers suivis et les principaux fichiers à la racine.

```text
NurtureAI/
├── app.py                       # Point d’entrée et navigation Streamlit
├── ecrans/                      # Accueil, Mon suivi, calendrier, assistant, rendez-vous
├── nurtureai/                   # Modules de l’application
│   ├── suivi/                   # Règles des parcours de suivi
│   │   ├── calculs.py           # Calculs de cycle et datation de grossesse
│   │   ├── calendrier.py        # Grille mensuelle et événements du parcours
│   │   ├── timeline.py          # Repères de la timeline de grossesse
│   │   └── fiches_hebdomadaires.py  # Fiches par semaine SA
│   ├── stockage/                # Import, export et sauvegarde locale
│   │   ├── persistance.py       # Validation et sérialisation JSON du profil
│   │   └── stockage_navigateur.py  # Composant Streamlit de stockage local
│   ├── assistant/               # Recherche, classification et génération
│   │   ├── corpus_documentaire.py
│   │   ├── recherche_documentaire.py
│   │   ├── contexte_documentaire.py
│   │   ├── citations_documentaires.py
│   │   ├── rapport_recherche.py
│   │   ├── intentions.py, classification_intentions.py, evaluation_intentions.py
│   │   ├── assistant_documentaire.py, messages_assistant.py
│   │   ├── assistant_groq.py, generation_groq.py
│   │   └── generation_simulee.py
│   └── rendez_vous/             # Fiches, préparation et contrôles
│       ├── fiches_rendez_vous.py
│       ├── preparation_rendez_vous.py
│       ├── securite_rendez_vous.py
│       └── fidelite_rendez_vous.py
├── modeles.py                   # Données et invariants du profil
├── interface_*.py               # Composants d’interface appelés par les écrans
├── etat_session.py              # État de session et transitions de parcours
├── outils/                      # Extraction locale PDF, Word, Excel et PowerPoint
│   └── extraire_document_corpus.py
├── donnees/
│   ├── application/             # Corpus documentaire, timeline et fiches
│   ├── essais/                  # Corpus fictifs et cas d’évaluation
│   └── revues/                  # Revue des sources et résultats des essais
├── laboratoires/                # Essais manuels et simulations
├── tests/
│   └── fixtures/                # Documents fictifs utilisés par les tests d’extraction
├── docs/
│   └── captures-v1/             # Captures de la démo V1
├── .github/
│   └── workflows/
│       └── tests.yml            # Suite de tests dans GitHub Actions
├── .devcontainer/               # Configuration de l’environnement de développement
├── requirements.txt            # Dépendances Python
├── RECETTE_V1.md                 # Scénarios de vérification V1
└── README.md
```

### Points d’entrée par usage

| Zone | Points d’entrée |
| --- | --- |
| Application | [app.py](app.py) pour la navigation et la session commune, [ecrans/](ecrans/) pour les pages Streamlit. |
| Règles de suivi | [modeles.py](modeles.py), [calculs.py](nurtureai/suivi/calculs.py), [calendrier.py](nurtureai/suivi/calendrier.py), [timeline.py](nurtureai/suivi/timeline.py) et [fiches_hebdomadaires.py](nurtureai/suivi/fiches_hebdomadaires.py). |
| Sauvegarde | [etat_session.py](etat_session.py), [persistance.py](nurtureai/stockage/persistance.py) et [stockage_navigateur.py](nurtureai/stockage/stockage_navigateur.py). |
| Assistant et rendez-vous | [interface_assistant.py](interface_assistant.py), [assistant_documentaire.py](nurtureai/assistant/assistant_documentaire.py), [generation_groq.py](nurtureai/assistant/generation_groq.py) et [nurtureai/rendez_vous/](nurtureai/rendez_vous/) pour les fiches et la préparation assistée. |
| Recherche documentaire | [nurtureai/assistant/](nurtureai/assistant/) pour la validation du corpus, le classement des passages et la résolution des références. |
| Sources et extraction | [donnees/](donnees/), [revue des sources](donnees/revues/REVUE_SOURCES.md), [couverture du corpus](donnees/revues/COUVERTURE_CORPUS.md) et [outils/](outils/). |
| Laboratoires | [laboratoires/](laboratoires/) pour les essais manuels de recherche, d’assistant, de classification et de fidélité. |
| Vérifications | [tests/](tests/), [workflow GitHub Actions](.github/workflows/tests.yml) et [RECETTE_V1.md](RECETTE_V1.md). |

## Limites

Les dates calculées sont indicatives. Elles ne confirment ni une ovulation ni une grossesse et ne constituent pas une méthode contraceptive.

Ce projet est en cours de développement.
