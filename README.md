<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="donnees/candidats/identite_v2_2/logos/nurtureai-horizontal-fond-sombre-1200.png">
    <img src="donnees/candidats/identite_v2_2/logos/nurtureai-horizontal-1200.png" width="370" alt="NurtureAI">
  </picture>
</p>

<h1 align="center">Du projet de conception au suivi de grossesse</h1>

<p align="center">
  <a href="https://nurture-ai.streamlit.app"><strong>Essayer la démo</strong></a> ·
  <a href="#galerie">Voir les écrans</a> ·
  <a href="#assistant-documentaire">Explorer le RAG</a> ·
  <a href="#prise-en-main">Installer</a> ·
  <a href="docs/GUIDE_UTILISATEUR.md">Guide utilisateur</a>
</p>

<p align="center">
  <a href="https://github.com/learn-moore/NurtureAI/releases/tag/v2.2.0"><img alt="Version 2.2.0" src="https://img.shields.io/badge/version-2.2.0-357960?style=flat-square"></a>
  <a href="https://github.com/learn-moore/NurtureAI/actions/workflows/tests.yml"><img alt="Tests Python sur main" src="https://github.com/learn-moore/NurtureAI/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="docs/RECETTE_V2_2.md"><img alt="1 648 tests réussis en V2.2" src="https://img.shields.io/badge/tests_V2.2-1_648-285B4B?style=flat-square"></a>
</p>

**NurtureAI** est une application web pédagogique en français. Elle réunit le journal du cycle, les étapes de la grossesse et la préparation des rendez-vous. Son assistant permet de poser une question et de retrouver les passages qui justifient la réponse.

[![Accueil de NurtureAI avec les deux parcours Conception et Grossesse](docs/captures-v2.2/accueil.png)](docs/captures-v2.2/accueil.png)

**Pour essayer sans clé API**, ouvrez la [démo](https://nurture-ai.streamlit.app), choisissez **Conception** et renseignez un cycle fictif. Retrouvez ensuite les mêmes repères dans le calendrier. Les outils de simulation permettent aussi un calcul ponctuel sans créer de parcours.

> Utilisez des données fictives sur la démo. Les estimations ne confirment ni une ovulation ni une grossesse et ne constituent pas une méthode contraceptive. Le prototype ne remplace pas un professionnel de santé.

## Galerie

<table>
<tr>
<td width="50%" valign="top">

<img src="donnees/candidats/identite_v2_2/icones-interface/vert/suivi-128.png" width="26" alt=""> **Cycle et conception**

[![Jour du cycle, prochaines règles estimées et diagramme circulaire](docs/captures-v2.2/conception.png)](docs/captures-v2.2/conception.png)

Le journal LH permet de rapprocher les observations des estimations du cycle.

</td>
<td width="50%" valign="top">

<img src="donnees/candidats/identite_v2_2/icones-application/icone-application-192.png" width="26" alt=""> **Grossesse semaine par semaine**

[![Fiche illustrée à 20 SA avec comparaison de taille](docs/captures-v2.2/guide.png)](docs/captures-v2.2/guide.png)

Les 43 fiches illustrées suivent le parcours de 0 à 42 semaines d’aménorrhée.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<img src="donnees/candidats/identite_v2_2/icones-interface/vert/calendrier-128.png" width="26" alt=""> **Calendrier et rendez-vous**

[![Calendrier mensuel avec date du jour encadrée et rendez-vous](docs/captures-v2.2/calendrier.png)](docs/captures-v2.2/calendrier.png)

Une date marquée donne accès à la fiche du rendez-vous et aux questions préparées.

</td>
<td width="50%" valign="top">

<img src="donnees/candidats/identite_v2_2/icones-application/avatar-assistant-128.png" width="26" alt=""> **Assistant documentaire**

[![Question sur les SA et les SG en aperçu local avant autorisation](docs/captures-v2.2/chat.png)](docs/captures-v2.2/chat.png)

L’aperçu local permet de relire les extraits avant de les transmettre au fournisseur choisi.

</td>
</tr>
</table>

<details>
<summary><strong>Voir les trois écrans mobiles</strong></summary>

<p align="center">
  <a href="docs/captures-v2.2/mobile-cycle.png"><img src="docs/captures-v2.2/mobile-cycle.png" width="30%" alt="Repères du cycle sur mobile"></a>
  <a href="docs/captures-v2.2/mobile-calendrier.png"><img src="docs/captures-v2.2/mobile-calendrier.png" width="30%" alt="Calendrier sur mobile"></a>
  <a href="docs/captures-v2.2/mobile.png"><img src="docs/captures-v2.2/mobile.png" width="30%" alt="Guide de grossesse à 20 SA sur mobile"></a>
</p>

</details>

_Captures de la V2.2.0 réalisées dans Chrome avec des profils fictifs. Vues mobiles émulées à 390 px. Cliquez sur un écran pour l’agrandir._

## Technologies utilisées

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.64-CC4141?style=flat-square&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-7.2-3F4F75?style=flat-square&logo=plotly&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-rappels-075985?style=flat-square&logo=sqlite&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-9.1-245B78?style=flat-square&logo=pytest&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-205CB0?style=flat-square&logo=githubactions&logoColor=white)

| Domaine | Choix techniques |
| --- | --- |
| Interface | Streamlit, CSS et Plotly pour les écrans, la navigation et les graphiques interactifs |
| Suivi | Modèles Python, calculs de dates et fuseaux horaires, profils JSON versionnés et stockage navigateur |
| IA générative | SDK Groq et HTTPX pour les API OpenAI, Anthropic et Google Gemini. Recherche lexicale, génération structurée et vérification des citations |
| Extraction | pypdf, python-docx, python-pptx, xlrd, openpyxl et markdown-it-py pour six formats |
| Déploiement | Streamlit Community Cloud pour la démo. SQLite et SMTP pour le service facultatif de courriel sur hébergement autonome |
| Qualité | pytest, Streamlit AppTest, simulations HTTP et GitHub Actions |

[Versions des dépendances](requirements.txt) · [Intégration continue](.github/workflows/tests.yml) · [Identité visuelle](docs/IDENTITE_V2_2.md)

## Choix de conception

- **Séparer les observations des estimations.** Le journal conserve les résultats des tests LH sans décaler automatiquement la fenêtre fertile. [Règles et sources](docs/TESTS_LH_V2_2.md)
- **Rendre les réponses vérifiables.** Le serveur contrôle les références de chaque affirmation avant l’audit par le modèle. Sur 191 questions de recette, les 174 classements historiques sont restés identiques et les 14 nouvelles questions ciblées ont retrouvé leurs passages. Trois autres cas explorent les limites du corpus. [Résultats détaillés](docs/RECETTE_V2_2.md#lot-e--comparaison-locale-du-17-décembre-2026)
- **Limiter les données envoyées.** La recherche et l’extraction fonctionnent sans clé. Le profil complet reste en dehors des requêtes IA et les documents privés nécessitent un accord ciblé. [Bilan et dette technique](docs/BILAN_V2_2.md)

## Assistant documentaire

Posez une question générale, par exemple « Quelle différence entre SA et SG ? ». En **Aperçu local** (par défaut), vérifiez les extraits et le modèle avant de choisir **Autoriser et envoyer**. Activez **Envoi direct pour cette session** pour envoyer les prochaines questions avec Entrée. Les extraits privés suspendent toujours cette action. Autorisez les passages affichés ou choisissez **Exclure ces extraits** pour préparer un aperçu public à confirmer.

Une relance comme « Et en SG ? » peut reprendre le thème du dernier échange public vérifié. Seul un thème prédéfini est repris. La reformulation est affichée dans le chat. **Nouvelle conversation** efface les échanges et conserve les réglages. Changer de fournisseur rétablit le mode local. Ne saisissez ni identité, ni dossier médical, ni clé dans la question.

### Architecture RAG et flux de réponse

Le corpus contient 47 passages. Pour les démarches françaises, les sources citées peuvent proposer un lien complémentaire vers ameli.fr. [Périmètre et hiérarchie des sources](docs/AMELI_V2_2.md) · [Comparaison sur 191 questions](docs/RECETTE_V2_2.md#lot-e--comparaison-locale-du-17-décembre-2026)

La génération augmentée par recherche documentaire (RAG) fournit au modèle des passages sélectionnés pour la question. La recherche lexicale se fait sur le serveur Streamlit. En mode local, l’utilisateur peut examiner les sources avant tout envoi de la question.

![Le serveur filtre les extraits, puis le fournisseur choisi classe la question, produit des faits et vérifie leurs preuves après accord. Le serveur reconstruit les citations ou s’abstient.](docs/assistant.svg)

[Agrandir le schéma](docs/assistant.svg) · [Architecture détaillée et code](docs/ASSISTANT_V2_1.md) · [Source Graphviz](docs/assistant.dot)

### Architecture technique du RAG

<details>
<summary><strong>Suivre une question de la saisie à la réponse, étape par étape</strong></summary>

Dans l’application, **la recherche précède la classification** et permet de suspendre tout envoi si des extraits privés sont retenus. Le diagramme suit une question admissible. Les sorties anticipées sont indiquées à droite des étapes concernées.

```text
Question utilisateur
    │  Streamlit · 2 000 caractères maximum
    ▼
Contrôle local des urgences
    │  Normalisation du texte et expressions régulières
    │  Urgence explicite → message local, aucun envoi
    ▼
Reprise éventuelle du sujet public ou demande de précision
    ▼
Recherche documentaire sur le serveur
    │  Corpus commun + passages privés activés
    │  Pondération lexicale et bonus de titre de 30 %
    │  Seuil de 25 % du meilleur score, 3 extraits maximum
    │  Aucun contexte utilisable → arrêt avant envoi
    ▼
Mode local ou direct · accord ciblé si extrait privé
    │  Numérotation des phrases et présentation des extraits
    │  Avant envoi, contrôle des messages, modèles, clé et quota
    ▼
Classification de l’intention · IA ①
    │  Question et consignes, sans les extraits
    │  Urgence → message de sécurité
    │  Demande personnelle ou hors cadre → arrêt
    ▼
Génération LLM souple et structurée · IA ②
    │  Question et extraits approuvés
    │  JSON → faits, identifiants de phrases et manques
    ▼
Validation locale des citations
    │  Contrôle du format et des identifiants de preuve
    │  Référence inconnue → brouillon bloqué
    │  Aucun fait → abstention sans audit
    ▼
Vérification sémantique groupée · IA ③
    │  Chaque fait est confronté à ses phrases justificatives
    │  La couverture est évaluée sur la question originale
    │  Audit mal formé ou incohérent → une reprise possible ④
    ▼
Réponse utilisateur
       Citations reconstruites pour les faits retenus
       Réponse complète, partielle ou abstention
```

**Pourquoi deux contrôles des citations ?** Si une affirmation cite la phrase `P3`, le serveur vérifie que `P3` figurait dans les extraits transmis. L’audit évalue ensuite si son contenu justifie réellement l’affirmation. Par exemple, une phrase qui définit les SA et les SG ne suffit pas à dater l’adoption de cette convention.

Le même modèle assure la génération et l’audit. Une reprise de l’audit conserve les mêmes données et dépend du quota disponible, soit **quatre appels maximum** par envoi. Un verdict défavorable valide ne déclenche pas de nouvelle tentative.

Une référence reconnue ne garantit pas la justesse de la réponse. Consultez le passage cité. Le signalement facultatif d’une réponse incomplète reste en session.

</details>

### Mes documents

Dans **Assistant → Mes documents**, importez jusqu’à huit fichiers de 5 Mo chacun (PDF avec texte, DOCX, PPTX, XLS, XLSX ou Markdown UTF-8). Renseignez leur provenance, relisez les passages proposés et activez uniquement ceux que vous souhaitez utiliser. La sélection est modifiable et chaque document peut être retiré.

L’analyse se fait sur le serveur, sans clé API. Un passage activé peut figurer dans l’aperçu transmis après accord. La bibliothèque est limitée à la session et ne rejoint ni le corpus commun ni l’export du profil. Gardez vos originaux. [Extraction et limites des formats](docs/ASSISTANT_V2_1.md#extraction-pour-la-revue-documentaire)

## Fournisseurs IA

Dans **Fournisseurs IA**, choisissez un service, saisissez sa clé masquée et cliquez sur **Vérifier et utiliser**. Le serveur consulte le catalogue du fournisseur sans envoyer de question. Les clés sont indépendantes et exclues du profil. Le changement de fournisseur efface les échanges et les aperçus. Aucune bascule automatique en cas d’erreur. [Gestion et retrait des clés](docs/GUIDE_UTILISATEUR.md#choisir-un-fournisseur-ia)

| Service | Modèles, principal en premier | API |
| --- | --- | --- |
| Groq (GroqCloud) | GPT-OSS 20B, GPT-OSS 120B, Qwen 3.8 27B | [Chat Completions](https://console.groq.com/docs/models) |
| OpenAI (ChatGPT) | GPT-5.4 mini, GPT-5.5 | [Responses](https://developers.openai.com/api/docs/models/gpt-5.4-mini) avec `store=false` |
| Anthropic (Claude) | Claude Haiku 4.5, Claude Sonnet 4.6 | [Messages](https://platform.claude.com/docs/en/api/messages/create) |
| Google (Gemini) | Gemini 3.1 Flash-Lite, Gemini 3.5 Flash-Lite | [generateContent](https://ai.google.dev/api/generate-content) |

Le modèle principal assure la classification et la préparation des rendez-vous. Les essais simulés vérifient les échanges techniques. La qualité et le coût des réponses réelles restent à mesurer.

<details>
<summary><strong>Configuration du déploiement et mémorisation de la clé Groq</strong></summary>

**Configuration du déploiement.** Le partage est désactivé par défaut. La présence de `GROQ_API_KEY` seule ne suffit pas. Pour la démo publique, laissez `GROQ_ALLOW_SERVER_KEY` absent ou à `false`. Sur une instance où le partage est voulu, renseignez les deux entrées à la racine des secrets Streamlit et utilisez le booléen TOML `GROQ_ALLOW_SERVER_KEY = true`. La clé personnelle reste prioritaire. Ne versionnez jamais `.streamlit/secrets.toml`. Les scripts de laboratoire exécutés directement ont leur propre configuration.

Pour Groq uniquement, la mémorisation facultative conserve la clé sans chiffrement dans le navigateur. **Retirer ma clé** la retire de NurtureAI. Pour la révoquer, utilisez la console Groq. En cas de quota atteint, consultez le délai affiché avant de réessayer. [Mode d’emploi complet](docs/GUIDE_UTILISATEUR.md#obtenir-une-clé-groq-groqcloud)

</details>

## Fonctionnalités du suivi

<details>
<summary><strong>Parcours, repères, calendrier, rendez-vous, notifications et simulateurs</strong></summary>

### Accueil et parcours

Sans parcours actif, l’accueil propose de commencer un projet de conception ou un suivi grossesse. Une fois le parcours créé, l’accueil affiche les repères enregistrés et un accès au prochain rendez-vous daté, s’il existe. **Reprendre mon suivi** ouvre le parcours actif.

#### Mon suivi

- **Conception.** Renseignez le début des dernières règles, la durée et la régularité du cycle. Examinez les estimations et le diagramme avant d’enregistrer vos repères. Le journal des tests LH permet de consulter les observations sur le diagramme et le calendrier sans déplacer les estimations. [Règles et limites](docs/TESTS_LH_V2_2.md).
- **Grossesse.** Utilisez la date des dernières règles ou la date prévue d’accouchement (DPA). Pour dater à partir de la DPA, précisez la convention de terme utilisée, 40 ou 41 semaines d’aménorrhée (SA). La chronologie situe les étapes du suivi. Les estimations en semaines de grossesse (SG) sont distinguées des SA.

#### Historique et reprise

Dans **Mon suivi → Historique des parcours**, consultez une archive en lecture seule. Sans parcours actif, **Reprendre ce parcours** crée un nouveau suivi du même type après confirmation de sauvegarde. Renseignez ses repères. Les rendez-vous restent dans l’archive. **Copier cette fiche sans date** reprend le type, les thèmes, les notes et les questions dans le nouveau suivi.

### Bébé semaine par semaine

Le guide est réservé aux **grossesses actives**. Il s’ouvre sur la semaine estimée si la datation le permet. Sans datation, les 43 fiches restent consultables. **Revenir à ma semaine** retrouve le repère du parcours après exploration. La navigation ne modifie aucune date.

[Voir les 43 illustrations](docs/serie-semaines.png) · [Six exemples](docs/echantillon-semaines.png) · [Sources et méthode](donnees/revues/EVOLUTION_SEMAINES.md)

Les comparaisons de taille couvrent 6 à 41 SA. À 20 SA, la mesure passe de la longueur tête-fesses à la longueur tête-talons. Comparez les valeurs écrites, les dessins ayant chacun leur échelle. Le guide s’arrête à 42 SA + 0 jour. Ces illustrations schématiques ne permettent pas d’interpréter une échographie.

### Calendrier

Choisissez un parcours et un mois. Un trait supérieur marque les jours passés, un cadre vert entoure aujourd’hui à Paris et les jours à venir restent sans marque. Les couleurs distinguent les repères déclarés et estimés. **Aujourd’hui** revient au mois courant.

Sélectionnez une date marquée 📅 pour retrouver ses rendez-vous, puis ouvrez la fiche voulue. Une vue en texte et la liste du mois complètent la grille. Consulter une archive ne la réactive pas.

### Mes rendez-vous

**Nouveau rendez-vous** ouvre une fiche pour le parcours actif. Ajoutez une date si elle est connue, les thèmes, notes et questions. Vous pouvez modifier, télécharger en texte ou supprimer la fiche. Une fiche sans date reste dans la liste.

#### Préparation assistée

Sélectionnez les notes ou questions à reformuler et relisez l’aperçu. Après accord, le fournisseur choisi peut intervenir jusqu’à trois fois pour contrôler la demande, proposer des questions et vérifier leur fidélité aux champs sélectionnés. Relisez et corrigez la proposition avant de confirmer l’ajout. Les contrôles peuvent manquer un ajout injustifié.

### Notifications et rappels

Ouvrez **Notifications** dans la barre latérale. Sous **Rappels intégrés**, choisissez **Me rappeler** (par défaut **La veille**) et **Heure du rappel**. Le dépliant **Fuseau et heures de silence** permet de régler les plages sans notification. Seules les fiches datées à venir du parcours actif sont retenues. Gardez l’application ouverte. Marquez un rappel comme lu ou ouvrez le rendez-vous. Les suggestions de préparation s’activent séparément. Les réglages sont limités à la session.

Le canal **Courriels** est disponible uniquement sur une instance équipée du service planifié. Vérifiez votre adresse avec le code reçu puis programmez les rappels. La validation du code annule les anciens rappels de cette adresse. Après actualisation, vérifiez à nouveau votre adresse pour mettre à jour ou supprimer une programmation antérieure. Le retrait reste possible même après perte du navigateur. Les notifications push ne sont pas proposées.

[Configuration du service de courriel et étude du push](docs/NOTIFICATIONS_V2_2.md)

### Outils de simulation

Les trois outils fonctionnent indépendamment du parcours. **Repères du cycle** permet de faire un calcul ponctuel. **Repères de grossesse** propose une estimation à partir des dernières règles ou de la DPA. **Ovulation et fenêtre fertile** présente les estimations sur un diagramme. Les saisies ne remplacent pas les repères enregistrés.

</details>

## Mes données et confidentialité

| Action | Effet |
| --- | --- |
| Sauvegarder | Le navigateur conserve le profil, les parcours, les repères et les fiches enregistrées. Vérifiez la confirmation avant de quitter. |
| Restaurer | Au démarrage, l’application relit la sauvegarde du même site dans ce navigateur. Si la lecture échoue, une session temporaire est possible. |
| Exporter et importer | Téléchargez le profil JSON avant de changer d’appareil. L’import validé remplace le profil de session sans fusion. Si son identifiant change, sauvegardez manuellement après import. |
| Effacer | L’effacement de session conserve la sauvegarde locale. L’effacement des deux demande confirmation. Les fichiers déjà téléchargés restent sur l’appareil. |

En cas de conflit entre onglets, exportez vos modifications avant de recharger. Les données du navigateur et les exports ne sont pas chiffrés par NurtureAI. Le serveur Streamlit traite les données nécessaires à la session. Le profil complet n’est pas automatiquement transmis au fournisseur choisi.

## Aide intégrée

Dans le menu latéral, ouvrez **Guide utilisateur** et choisissez une rubrique. Le contenu provient du [guide du dépôt](docs/GUIDE_UTILISATEUR.md). Le pied de page donne accès à **Besoin d’aide en urgence ?**.

## Prise en main

Depuis la racine du dépôt, sur macOS ou Linux avec Python 3.12 installé, créez un environnement virtuel et lancez l’application.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

Ouvrez l’adresse indiquée dans le terminal. Pour un premier essai, choisissez **Outils de simulation** et explorez une fenêtre fertile sans enregistrer de parcours. Pour voir les fiches illustrées, démarrez un suivi grossesse. Arrêtez le serveur avec **Ctrl+C**.

## Tests et laboratoires

Avec l’environnement virtuel actif, lancez la suite de tests puis, selon le changement, un essai local ciblé.

```bash
python -m pytest -q
python -m laboratoires assistant --cas PART-1
python -m laboratoires corpus
```

La commande commune n’envoie rien au fournisseur choisi. La commande `corpus` compare les 40 passages de V2.1 aux 47 passages de V2.2 sur 191 questions. Le laboratoire de simulation utilise des réponses prédéfinies. Les tests de l’application vérifient le parcours intégré. [Choisir un essai, relire une session ou retrouver les anciens comparatifs](laboratoires/README.md)

## Organisation du dépôt

| Emplacement | Rôle |
| --- | --- |
| [app.py](app.py) et [ecrans](ecrans/) | Navigation, restauration du profil et pages Streamlit |
| [nurtureai](nurtureai/) | Modèles, interface, calculs, stockage, assistant et rendez-vous |
| [donnees/application](donnees/application/) et [donnees/candidats](donnees/candidats/) | Corpus actif, contenus du suivi et série illustrée utilisée par le guide |
| [donnees/revues](donnees/revues/) et [donnees/essais](donnees/essais/) | Provenance, relectures et jeux d’évaluation |
| [outils](outils/), [laboratoires](laboratoires/) et [tests](tests/) | Extraction, essais reproductibles et tests automatisés |

## Versions et recettes

- **[V2.2.0](https://github.com/learn-moore/NurtureAI/releases/tag/v2.2.0)** · [Bilan et dette technique](docs/BILAN_V2_2.md) · [Notes de publication](docs/NOTES_V2_2.md) · [Cadrage et kanban](docs/CADRAGE_V2_2.md) · [Recette](docs/RECETTE_V2_2.md)
- **V2.1.0 publiée** · [Notes](docs/NOTES_V2_1.md) · [Recette](docs/RECETTE_V2_1.md)
- **Archives** · [V2](docs/RECETTE_V2.md) · [Captures V2](docs/captures-v2/) · [V1](docs/RECETTE_V1.md) · [Captures V1](docs/captures-v1/)

Les notes de travail dans `docs/local/`, les secrets, les bases de rappels et les environnements virtuels sont exclus du dépôt. Les documents publics utiles à l’installation sont accessibles depuis ce README.
