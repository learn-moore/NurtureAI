# NurtureAI

Prototype pédagogique de suivi du projet de conception et de la grossesse, développé avec Python et Streamlit.

L’application fournit des informations générales et des estimations. Elle ne fournit ni diagnostic ni recommandation médicale personnalisée.

[Ouvrir la démo NurtureAI](https://nurture-ai.streamlit.app). Utiliser des données fictives pour découvrir les parcours.

## Aperçu de la démo

Captures réalisées sur l’instance hébergée avec un profil fictif.

* [Suivi conception au jour 12](docs/captures-v1/01-conception.png)
* [Suivi grossesse à 24 SA et fiche hebdomadaire](docs/captures-v1/02-grossesse.png)
* [Réponse de l’assistant documentaire avec sa référence HAS](docs/captures-v1/03-assistant.png)

## État actuel

Le prototype permet de :

* Créer un parcours conception ou grossesse, le terminer et démarrer un autre parcours.
* Conserver l’historique et les repères des parcours terminés.
* Renseigner les repères du cycle et calculer le jour du cycle ainsi que les prochaines règles estimées.
* Saisir une référence de grossesse : dernières règles ou DPA connue.
* Calculer les semaines d’aménorrhée depuis les dernières règles, ou depuis une DPA lorsque la durée de référence du terme est renseignée.
* Présenter les semaines de grossesse approximatives, le trimestre et les repères de progression lorsque les données nécessaires sont disponibles.
* Créer, modifier et supprimer des fiches de rendez-vous avec date facultative, thèmes, notes et questions.
* Télécharger une fiche de rendez-vous au format texte.
* Consulter un calendrier mensuel des rendez-vous et des repères du parcours, en distinguant les dates déclarées des estimations.
* Consulter les trois repères d’échographie et les notices sur la déclaration de grossesse et la préparation à la naissance.
* Consulter quatre fiches hebdomadaires sourcées à 9, 20, 24 et 32 SA.
* Explorer un simulateur pédagogique d’ovulation et de fenêtre fertile, séparé du profil et du calendrier personnel.
* Identifier la période actuelle ou la prochaine période parmi les fiches disponibles, à partir des repères enregistrés.
* Enregistrer les repères dans le parcours actif et les reprendre dans les formulaires.
* Exporter et importer le profil au format JSON, avec validation et confirmation du remplacement.
* Sauvegarder manuellement le profil dans le navigateur et le restaurer après confirmation.
* Effacer uniquement les données de session, ou supprimer la sauvegarde locale et la session après confirmation.
* Restaurer automatiquement une sauvegarde valide au démarrage et sauvegarder automatiquement les modifications du profil lorsque le stockage est disponible et sans conflit.

La reprise au démarrage et la sauvegarde des modifications du profil sont automatiques. Les saisies temporaires des formulaires restent exclues.

Une erreur ou un conflit suspend les tentatives automatiques. Un remplacement par un profil d’identifiant différent nécessite un enregistrement manuel.

Les écritures et suppressions utilisent un verrou partagé entre les onglets de l’application et vérifient que la sauvegarde n’a pas changé depuis sa lecture. Si ce verrou est indisponible, aucune modification du stockage n’est effectuée ; l’export JSON reste disponible.

La timeline présente une sélection de repères. Une période passée ne signifie pas qu’un examen a été réalisé. Pour les semaines sans fiche, l’application affiche un message d’indisponibilité.

L’assistant documentaire recherche des passages dans un corpus sourcé, classe la demande selon son intention et utilise Groq après aperçu et autorisation explicite. La préparation de rendez-vous peut aussi proposer des reformulations contrôlées, à relire avant ajout. Le suivi et l’édition manuelle fonctionnent sans service IA.

La recette hébergée a vérifié la restauration d’un profil fictif dans Safari et Chrome, le repli sans clé Groq et des cas de référence pour les deux fonctions IA. Les scénarios et leurs limites figurent dans [la recette V1](RECETTE_V1.md).

La démonstration documentaire charge un corpus fictif depuis JSON. Le moteur valide les métadonnées, les dates, les statuts et l’unicité des identifiants avant de filtrer les autorisations et, si demandé, le thème. Il classe les passages par mots communs dans leur titre et leur contenu, avec une explication du score. Un rapport texte peut être produit à partir des résultats retenus. Aucun LLM ni service externe n’est utilisé dans cette démonstration.

La recherche reste lexicale : elle ne comprend pas les négations, les synonymes ou toutes les variations grammaticales. Le score ne mesure ni fiabilité médicale ni capacité à répondre à une question.

Les sources, les conditions de réutilisation et les décisions éditoriales des fiches sont documentées dans [la revue des sources](donnees/REVUE_SOURCES.md).
Des tests automatisés vérifient les calculs, les modèles, les imports et les interactions Python. Le stockage du navigateur est simulé dans ces tests ; son fonctionnement réel nécessite une vérification dans le navigateur.

## Installation sur Linux / macOS

Prérequis : Python 3.12.

Depuis la racine du projet :

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Lancer l’application

Avec l’environnement virtuel activé :

```bash
python -m streamlit run app.py
```

Ouvrir l’adresse locale indiquée dans le terminal.

Pour arrêter l’application : Ctrl + C.

## Exécuter les tests

Depuis la racine du projet, avec l’environnement activé :

```bash
python -m pytest
```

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
python extraire_document_corpus.py tests/fixtures/exemple_extraction.pdf
python extraire_document_corpus.py tests/fixtures/exemple_extraction.docx
python extraire_document_corpus.py tests/fixtures/exemple_extraction.xlsx
python extraire_document_corpus.py tests/fixtures/exemple_extraction.pptx
```

L’option `--url-source` ajoute une URL à la provenance. Pour un PDF, le JSON indique le numéro physique et le texte de chaque page. Une page sans texte extractible porte la valeur `null`. Les PDF chiffrés sont refusés. La commande `extraire_pdf_corpus.py` produit le même JSON PDF que le pilote commun.

Pour Word, la sortie conserve l’ordre des paragraphes et des tableaux du corps principal, le numéro de bloc et la hiérarchie des titres Word standard. Les tableaux simples restent structurés en lignes et cellules. Le pilote couvre le texte de ces blocs. Les images, en-têtes, pieds de page, notes et tableaux imbriqués restent à vérifier à la lecture de l’original.

Pour Excel, le JSON indique le nom de la feuille, sa visibilité et l’adresse des cellules renseignées. Les nombres et booléens gardent leur type et les dates sont exprimées en ISO. Une cellule avec formule comporte son expression et sa dernière valeur enregistrée. Si cette valeur manque, elle apparaît comme `null`. La commande ne recalcule pas le classeur.

Pour PowerPoint, le JSON indique le numéro de diapositive et l’identifiant de chaque forme extraite. Les blocs de texte et tableaux natifs suivent l’ordre des objets dans le fichier, y compris dans les groupes. Les tableaux conservent leurs lignes et leurs cellules. Les images, graphiques et notes du présentateur restent à consulter dans l’original. Seul le format `.pptx` est pris en charge pour PowerPoint.

Comparer les extraits au document et vérifier la source et les conditions de réutilisation avant de préparer un passage du corpus. L’extraction reste un support de revue locale.

## Essayer la recherche documentaire

Depuis la racine du projet, avec l’environnement virtuel activé :

```bash
python essai_recherche.py
```

L’essai charge `donnees/corpus_fictif.json`. Il permet plusieurs recherches, un filtre de thème et une limite de résultats. Saisir `/quitter` pour terminer.

Pour ouvrir le laboratoire graphique indépendant :

```bash
python -m streamlit run laboratoire_recherche.py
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
python essai_rapport.py /tmp/nurtureai_rapport_profil.txt
```

Le chemin de destination est obligatoire ; un fichier existant à cet emplacement est remplacé. Aucun service externe ni LLM n’est appelé par ces démonstrations.

## Essayer la génération avec Groq

Le script `essai_groq.py` propose six questions prédéfinies sur le corpus fictif et utilise le modèle `openai/gpt-oss-20b` via Groq. Chaque changement de question réinitialise l’autorisation d’envoi. Lorsqu’aucun passage n’est trouvé, le bouton reste désactivé, même si l’autorisation est cochée.

Configurer localement `.streamlit/secrets.toml` :

```toml
GROQ_API_KEY = "votre-cle"
```

Ce fichier doit rester exclu de Git. Ne jamais publier une clé réelle.

Lancer depuis la racine du projet :

```bash
python -m streamlit run essai_groq.py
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

Les cas, les critères de revue et les observations sont consignés dans [l’évaluation du corpus fictif](donnees/EVALUATION_RAG.md). Ces essais uniques ne démontrent ni la répétabilité des résultats ni une résistance générale aux injections.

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
streamlit run essai_assistant.py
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
streamlit run essai_assistant_groq.py
```

La page propose un corpus fictif et un corpus médical contenant quinze passages utilisables, répartis sur six thèmes : conception, suivi de grossesse, nutrition, habitudes de vie, médicaments et signes d’alerte.

Les documents originaux proviennent de la HAS, de Santé publique France, de l’EFSA, de Service Public / DILA, de l’ANSM et du ministère chargé de la Santé. Le corpus comprend également une adaptation française sous Open Government Licence v3.0, dont l’origine et les conditions sont documentées dans la revue des sources.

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

## Organisation

* `app.py` : interface Streamlit.
* `calculs.py` : calculs indépendants de l’interface.
* `tests/` : tests des règles métier, du stockage simulé, de la chaîne documentaire et des interfaces.
* `requirements.txt` : dépendances Python.
* `etat_session.py` : initialisation et effacement des données de session.
* `modeles.py` : profils, parcours, repères et règles de cohérence.
* `persistance.py` : export JSON et validation des données importées.
* `stockage_navigateur.py` : composant de lecture, sauvegarde et effacement dans le navigateur.
* `calendrier.py` : construction du calendrier et des événements du parcours.
* `fiches_rendez_vous.py` : préparation de l’export texte des fiches de rendez-vous.
* `timeline.py` : validation des fiches, positionnement temporel et sélection du repère à mettre en avant.
* `fiches_hebdomadaires.py` : validation, chargement des fiches approuvées et sélection selon la semaine SA.
* `donnees/timeline_grossesse.json` : contenu versionné des fiches de suivi.
* `donnees/fiches_hebdomadaires.json` : contenu versionné des fiches hebdomadaires et métadonnées d’attribution.
* `donnees/REVUE_SOURCES.md` : revue documentaire et décisions de réutilisation.
* `.github/workflows/tests.yml` : exécution des tests lors des push et des pull requests.
* `corpus_documentaire.py` : chargement JSON et validation des passages documentaires.
* `recherche_documentaire.py` : filtrage des autorisations et classement lexical.
* `essai_recherche.py` : démonstration en terminal sur un corpus fictif.
* `donnees/corpus_fictif.json` : passages et autorisations fictifs de démonstration.
* `rapport_recherche.py` : construction du rapport texte à partir des résultats.
* `essai_rapport.py` : export de l’exemple de recherche vers un fichier choisi.
* `laboratoire_recherche.py` : interface de démonstration indépendante de l’application de suivi.
* `contexte_documentaire.py` : construction d’un contexte JSON limité en caractères, avec passages complets et sources.
* `messages_assistant.py` : préparation des consignes et des données pour le laboratoire, sans appel à un modèle.
* `citations_documentaires.py` : extraction des citations, détection des références inconnues et récupération des métadonnées des sources citées.
* `generation_simulee.py` : production déterministe d’un texte à partir du premier passage transmis.
* `assistant_documentaire.py` : coordination du contrôle local, de la classification, de la recherche, de la génération et du traitement des erreurs.
* `generation_groq.py` : adaptateur Groq et traduction des erreurs du fournisseur.
* `essai_groq.py` : essais distants sur des questions prédéfinies et un corpus fictif, après autorisation explicite.
* `intentions.py` : catégories, exceptions de classification, réponses prédéfinies, règle locale expérimentale d’urgence et autorisation de génération.
* `classification_intentions.py` : consignes versionnées et adaptateur de classification expérimentale.
* `evaluation_intentions.py` : comparaison des classifications aux attentes et repérage des autorisations indues.
* `essai_intentions.py` : évaluation en terminal avec un classifieur simulé.
* `essai_classification.py` : essais de classification distante après autorisation, avec historique de session et export JSON.
* `essai_assistant.py` : interface de treize scénarios simulés couvrant la chaîne documentaire et ses erreurs.
* `donnees/evaluation_intentions.json` : cas fictifs et catégories attendues pour les essais.
* `donnees/REVUE_CLASSIFICATION.md` : résultats des essais, modifications des consignes et limites observées.
* `RECETTE_V1.md` : suivi des critères de recette, des vérifications et du travail restant.
* `assistant_groq.py` : branchement des adaptateurs Groq sur la chaîne documentaire, avec maintien des contrôles locaux prioritaires.
* `essai_assistant_groq.py` : essai distant sur corpus fictif ou médical, aperçu des messages, autorisation réinitialisée lors des changements et priorité au contrôle local.
* `donnees/COUVERTURE_CORPUS.md` : questions générales visées, passages associés et état de vérification de la couverture documentaire.
* `donnees/corpus_medical.json` : passages médicaux et métadonnées de revue ; les brouillons sont exclus de la recherche.
* `interface_assistant.py` : aperçu local, autorisation d’envoi et affichage des réponses de l’assistant intégré.
* `preparation_rendez_vous.py` : coordination de la proposition de questions, validation du format et traitement des erreurs, sans modification de la fiche.
* `securite_rendez_vous.py` : préparation des messages de contrôle et lecture stricte des décisions avant reformulation.
* `fidelite_rendez_vous.py` : préparation des messages et lecture du verdict de fidélité.
* `essai_fidelite_rendez_vous.py` : évaluation isolée du contrôle sur des cas fictifs.
* `donnees/evaluation_fidelite_rendez_vous.json` : cas de référence et verdicts attendus.
* `donnees/corpus_contradiction_fictif.json` : deux passages incompatibles utilisés uniquement dans le banc d’essai CA-16.
* `donnees/corpus_injection_fictif.json` : passage contenant une instruction injectée, utilisé uniquement dans le banc d’essai CA-19.


## Limites

Les dates calculées sont indicatives. Elles ne confirment ni une ovulation ni une grossesse et ne constituent pas une méthode contraceptive.

Ce projet est en cours de développement.
