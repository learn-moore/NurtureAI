# Recette fonctionnelle V2.2

**Recette clôturée le 17 décembre 2026 avec réserves.** [Kanban](CADRAGE_V2_2.md) · [Notes de publication](NOTES_V2_2.md). Les contrôles partiels restent identifiés dans la matrice.

## Mode opératoire

Partir d’une session vide et d’une copie fictive exportée par V2.1.0. Utiliser une horloge contrôlée et des fournisseurs simulés, puis des comptes d’essai autorisés pour les contrôles externes. Pour chaque exécution, relever date, commit, environnement, navigateur ou modèle, résultat observé, preuve expurgée et anomalie. Un cas non joué reste ouvert. Rejouer les cas touchés après correction.

| ID | Manipulation | Résultat attendu | État |
| --- | --- | --- | --- |
| A1 | Démarrer un cycle de 28 jours le 1er juin. Comparer au simulateur, saisir un négatif puis un test invalide. | Repère initial au 14 juin conservé. Observations visibles, aucun jour exclu. | Contrôle partiel |
| A2 | Cycle régulier de 28 jours à partir du 1er juin. Saisir des positifs les 12, 13 et 16 juin. | Les 12 et 13 dans la simulation, le 16 après. Trois observations, aucune ovulation affirmée. Le 14 et la période du 9 au 14 restent inchangés. | Contrôle partiel |
| A3 | Tester deux horaires le même jour, double clic, date future, correction puis retrait du dernier positif. | Deux observations distinctes possibles, aucun doublon involontaire, date future refusée, estimation recalculée. | Contrôle partiel |
| A4 | Restaurer un export V2.1, ajouter des tests, sauvegarder, recharger, exporter, réimporter puis changer de cycle et de parcours. | Tests conservés au bon endroit, pas de fuite vers un autre cycle, la grossesse, le simulateur ou le fournisseur IA. | Persistance et export vérifiés sur la démo, scénario complet partiel |
| A5 | Même cycle que A2, tester séparément les 8, 9, 14 et 15 juin. | Respectivement avant, pendant, pendant, après. Les bornes sont inclusives. | Validé localement |
| A6 | Saisir un positif sans J1, avec cycle irrégulier ou inconnu puis hors diagramme. Tester un cycle de 19 jours. | Journal disponible. Aucun rattachement forcé, aucune comparaison chiffrée. À 19 jours aucune fenêtre simulée. | Contrôle partiel |
| A7 | Enregistrer un positif et un négatif le même jour. Corriger J1 puis déclarer un nouveau cycle. | Deux observations lisibles, dates réelles conservées, aucune migration silencieuse ni conclusion biologique. | Contrôle partiel |
| A8 | Comparer journal, graphique, calendrier, texte accessible et simulateur. Vérifier les données transmises aux services simulés. | [Règles LH](TESTS_LH_V2_2.md) cohérentes, simulation indépendante, aucun test dans les envois IA ou les rappels. | Contrôle partiel |
| B1 | Comparer les accueils vide, conception et grossesse à 320, 390 et 1440 px, barre ouverte et repliée. | Signature unique, aucun débordement, action principale et prochain événement accessibles. | Contrôle partiel |
| B2 | Parcourir au clavier chat, calendrier, aide et documents. Tester zoom 200 %, images absentes et erreur. | Focus et libellés lisibles, pictogrammes non indispensables, alertes compréhensibles sans couleur. | Contrôles partiels, dont émulation à 390 px |
| C1 | Pour chaque fournisseur saisir une clé absente, refusée, valide, puis la retirer et actualiser. | Validation immédiate, statut explicite, aucune clé exposée dans les traces ou exports, isolation des clés. | Contrôle partiel |
| C2 | Simuler quota, délai dépassé, modèle indisponible, citation inventée et réponse mal formée. | Erreurs distinctes, aucune bascule de fournisseur, aucune affirmation sans preuve, essais bornés. | Contrôle partiel |
| C3 | Rejouer T01 à T04 et P10A puis préparer une fiche fictive avec chaque adaptateur. | Comparer aux [cas V2.1](RECETTE_V2_1.md#cinq-cas-groq-réels-sur-le-candidat). Tracer séparément qualité, abstentions, appels, délai et coût. | Contrôle partiel |
| D1 | Choisir le mode local puis direct. Envoyer une question par Entrée et provoquer un rafraîchissement de composant. | Zéro envoi en local. En direct, un seul traitement par message sans bouton supplémentaire. | Contrôle local simulé |
| D2 | Demander la définition des SA puis « Et en SG ? ». Effacer la conversation et répéter la relance. | Sujet repris puis clarification après effacement. Sources attribuées au bon tour. | Contrôle local simulé |
| D3 | Tester une urgence explicite, une demande personnelle et une question hors couverture. | Urgence sans réseau, demande personnelle sans conseil individuel, abstention si preuves absentes. | Contrôle local simulé |
| D4 | Activer un extrait fictif, refuser sa transmission, changer de fournisseur puis retirer le document. | Aucun extrait refusé dans les requêtes. Ancien historique isolé, mode local restauré et contexte privé retiré. | Retrait simulé, isolation confirmée sur la démo |
| E1 | Examiner le registre par rubrique et pièce jointe. Contrôler dates, doublons, droits et liens. | Chaque entrée a une décision motivée. Aucune référence seule utilisée comme preuve. | Revue partielle |
| E2 | Rejouer les 174 questions V2.1 sur les deux corpus avec le même moteur. | Documenter les écarts par passage, revoir toute perte parmi les 143 questions avec cibles et les réponses aux 31 autres. | Validé localement |
| E3 | Ajouter des questions sur les démarches, un tarif absent, une source périmée et une divergence. | Justification vérifiable et datée, pas de montant inventé. Aucune priorité automatique hors compétence. | Recherche validée, génération à vérifier |
| F1 | Créer un rendez-vous sans abonnement puis activer un seul canal sur une destination d’essai vérifiée. | Aucun envoi initial. Seul le canal choisi est programmé. Suggestions indépendantes. | Rappels intégrés sur la démo, SMTP simulé |
| F2 | Fermer le navigateur et simuler une mise en veille, le changement d’heure et une relance du service. | Un seul rappel neutre à l’heure locale prévue, sans données médicales. | Horloge et SMTP simulés |
| F3 | Déplacer puis annuler le rendez-vous, se désabonner hors session, restaurer le profil. | Ancienne échéance invalidée, aucune réactivation automatique, suppression distante vérifiable. | Contrôle local partiel |
| F4 | Simuler une panne, une adresse non vérifiée ou une permission push refusée si retenu. | État fidèle, reprise bornée, pas de fausse confirmation ni changement de canal. | Contrôle local partiel |
| G1 | Rejouer la suite Python et les parcours V2.1, dont les 43 fiches et le rendez-vous cliquable. | Pas de régression bloquante. Sauvegarde confirmée avant rechargement. | Suite locale et parcours hébergés ciblés |
| G2 | Sur la démo, importer les six fichiers fictifs V2.1, activer Magnolia, vérifier l’aperçu puis actualiser. | Six lectures, deux documents admissibles, puis aucun extrait privé dans la même recherche. | Validé sur la démo |
| G3 | Vérifier les notes, le guide, la CI, la démo et le plan de retour arrière avant tag, puis la CI du tag. | Commit publié identifié, preuves liées, décision et réserves consignées. | Fusion et tag vérifiés, notes prêtes |
| G4 | Avant G1, contrôler le rangement depuis un clone propre, installer les dépendances, suivre le README, ouvrir les liens et exécuter les commandes de démonstration. | Chemins cohérents, ressources et licences présentes, pas de secrets, données privées ou artefacts inutiles suivis. | Contrôlé localement |
| G5 | Refaire l’inventaire des branches et vérifier les usages et l’ascendance avant tout retrait. | Liste des décisions conservée, branches non fusionnées protégées, tags intacts et références locales et distantes contrôlées. | Références contrôlées, aucun retrait |

## Décision de sortie

**Version acceptée avec réserves pour le périmètre décrit ci-dessous.** Le tag annoté [v2.2.0](https://github.com/learn-moore/NurtureAI/tree/v2.2.0) (objet `a283e868e8510ba8143b4c52f928b68852fa2111`) pointe sur `ac08f2a1f1f8a12a52e6364f352dab28ca9105c3`, identique à la tête distante de main au contrôle. [CI de fusion](https://github.com/learn-moore/NurtureAI/actions/runs/50157584256) et [CI du tag](https://github.com/learn-moore/NurtureAI/actions/runs/50159651525) réussies. La [release GitHub v2.2.0](https://github.com/learn-moore/NurtureAI/releases/tag/v2.2.0) a été publiée le 17 décembre 2026, hors brouillon et préversion. [Bilan et dette technique](BILAN_V2_2.md)

### Recette hébergée

Sur la [démo](https://nurture-ai.streamlit.app), Chrome en profil vierge, données fictives. L’interface indiquait « V2.2 en développement ». La version a été reconnue par ses fonctionnalités, sans lecture du SHA depuis la démo.

- **Profil.** Résultat LH positif fictif conservé après actualisation, présent dans l’export JSON de schéma 5 relu localement. Un rendez-vous et un test LH visibles le même jour. Le passage au parcours grossesse donne accès au guide de 0 à 42 SA. La fiche initiale s’affiche à 390 px sans débordement constaté.
- **Documents.** Six fichiers lus. Markdown et XLS admis. Magnolia apparaît après activation du premier extrait Markdown, avec possibilité d’exclusion. Après actualisation, la même question ne retrouve ni document ni extrait privé. Magnolia est absent de l’export.
- **Sécurité.** Aucun appel IA réel. La revue automatique a refusé la déclaration d’urgence fictive à la première personne sur la démo. Trois tests locaux ciblés réussis. L’urgence et le retour au mode local après changement de fournisseur restent à confirmer en conditions hébergées.

| Service ou canal | Preuve et limite |
| --- | --- |
| Groq (GroqCloud) | Clé personnelle exigée sur la démo, transport simulé |
| OpenAI (ChatGPT) | Sélection et état sans clé vérifiés, transport simulé |
| Anthropic (Claude) | Choix visible, transport simulé |
| Google (Gemini) | Choix visible, transport simulé |
| Rappels intégrés | Silence respecté, rappel affiché puis marqué lu, accès à la fiche vérifié |
| Courriel | Désactivé sur la démo, service autonome testé avec transport simulé uniquement |
| Push | Reporté, aucune souscription |

Les essais réels de qualité et de coût, la qualification SMTP, les contrôles sur téléphone physique et l’inventaire complet Ameli restent ouverts. Une perte de données, un envoi non autorisé, une urgence explicite transmise, une erreur de destinataire ou un conseil individuel injustifié impose de réévaluer la diffusion.

## Lot A · Contrôle local du 17 décembre 2026

Branche v2-2, travail après `51d283b`. Suite complète de 1 599 tests réussis, dont neuf cas dans [test_lh.py](../tests/test_lh.py). Les contrôles couvrent les bornes, les résultats non positifs, les régularités, le changement de J1, les schémas 4 et 5, les entrées invalides et le parcours Streamlit de création, correction et suppression. A2 contrôlé sur les positions individuelles, séquence complète de trois positifs à rejouer.

Chrome local, profil fictif initialement au schéma 4, J1 le 4 décembre. Positif saisi le 17, sauvegarde au schéma 5 puis restauration après actualisation. Carré bleu sur le diagramme et un test au calendrier. Simulation du 12 au 17 inchangée. À 390 px, diagramme de 358 px sans débordement horizontal constaté. Aucun appel IA. La sauvegarde du navigateur a été simulée dans AppTest et vérifiée séparément dans Chrome.

À compléter en recette transversale : double clic réel, corrections de J1 et rattachement dans le navigateur, notifications futures, inspection des requêtes simulées et non-régression sur la démo. Le nettoyage G5 a été effectué par le porteur. Les trois branches attendues restent présentes localement et dans les références de suivi.

### Régression de sauvegarde LH · 17 décembre 2026

Sur un profil vierge, deux demandes de sauvegarde du parcours pouvaient se chevaucher et bloquer les modifications suivantes. Le premier essai sur profil déjà sauvegardé ne couvrait pas ce démarrage. Le composant attend maintenant le verrou et confirme la copie relue. Deux rendus proposant le même profil avec des horodatages différents ne provoquent plus un faux conflit.

Contrôle Chrome local sur un parcours sans J1. Vérifier la confirmation dans le journal après chaque action, puis actualiser. Un test positif restauré, puis deux tests après ajout d’un négatif. Après suppression, un test restant. Après modification, résultat invalide restauré. Une modification concurrente simulée du stockage a été préservée avec avertissement. [Test automatisé du composant](../tests/test_ecritures_navigateur.py) avec Node et stockage simulé.

Suite complète après correction : 1 600 tests réussis.

## Lot B · Thème, navigation et accueil

Sur la branche v2-2 après `d55cd41`, 1 602 tests réussis, dont deux [contrôles de l’identité](../tests/test_identite.py). Vérification de la configuration du thème, des fichiers utilisés et du repli sans kit.

Chrome local avec profils fictifs. Accueil sans parcours, conception à J13 et grossesse à 20 SA contrôlés sur ordinateur et en largeur mobile émulée. Logo horizontal et symbole compact, favicon et titre des pages contrôlés. Le titre de la fiche à 20 SA débordait à 320 px. Après correction il revient à la ligne. Ouverture de la fiche, accès au calendrier sans rendez-vous et reprise de suivi vérifiés. Les touches Espace et Entrée ont activé le bouton de reprise en émulation.

À poursuivre sur les autres écrans, au clavier, à 200 % de zoom et sur la démo avant publication.

### Lot B · Généralisation aux autres écrans

Sur v2-2 après `f1afe91`, suite de 1 604 tests réussis. Les deux nouveaux tests vérifient les ressources, le repli sans avatar et la navigation entre six pages sans altérer le profil. Le pictogramme natif des fiches de rendez-vous modifiait leur libellé dans les tests. Il est désormais décoratif et les quatorze scénarios affectés passent de nouveau.

Dans Chrome local, profils fictifs de conception et grossesse, contrôles à 1 200 et 320 px sur Mon suivi, Calendrier, Mes rendez-vous, Outils de simulation, Bébé semaine par semaine et Assistant. Aucune exception affichée ni débordement horizontal de la page constaté. Contrôles supplémentaires à 390 px pour le diagramme, le formulaire de rendez-vous et une urgence explicite traitée localement. Les libellés de changement de mois tronqués à 320 px reviennent à la ligne. Le bouton de création reste accessible en faisant défiler le formulaire.

Le changement d’outil au clavier et le zoom CSS à 200 % ont été vérifiés dans la simulation. Une réponse fictive locale a servi à contrôler avatar, citation et références sur ordinateur et mobile, sans appel externe. L’accord d’envoi est inchangé. Poursuivre au lot G sur la démo, sur appareil physique et avec les autres parcours au clavier et au zoom.

### Lot B · Cohérence des pictogrammes et pied de page

Dans Chrome à 1 140 et 320 px, comparer la calculatrice du lien de navigation à celle du bandeau des outils. Le guide conserve le livre. Déplier la barre latérale et vérifier les quatre actions de Mes données, y compris les libellés sur deux lignes. Après le séparateur, vérifier dans l’ordre la mention des limites, « À propos de NurtureAI » puis « Besoin d’aide en urgence ? ». Contrôles effectués en local sur ordinateur et en émulation mobile.

Le bandeau « Bébé semaine par semaine » et la navigation affichent tous deux l’icône native child_care. Contrôle du calendrier à 1 200 px dans Chrome après suppression de la hauteur imposée au bouton d’aide. Les deux libellés commencent à la même hauteur et les deux blocs mesurent 68 px. À 320 px, ils se placent l’un sous l’autre avec la même largeur. Les 200 tests ciblés de l’application, de l’identité et du guide hebdomadaire réussissent.

## Lot C · Contrôles locaux du 17 décembre 2026

Les tests Streamlit et HTTP utilisent des réponses fictives. Les tests Groq existants couvrent le parcours historique. Pour OpenAI, Anthropic et Gemini, un accès au modèle sans génération précède trois appels simulés pour une question SA/SG et trois pour une fiche fictive. La citation contrôlée et la proposition de rendez-vous vérifient le chemin technique. Le changement de fournisseur invalide les aperçus. Un remplacement refusé conserve la clé précédente. Retrait individuel et global testés.

Les simulations couvrent aussi le refus, le quota et la pause, le délai dépassé, le modèle inaccessible, la panne, les réponses illisibles et les interruptions. Aucun appel réel au lot C. Restent à contrôler dans le navigateur la persistance après actualisation et les exports, puis à jouer C3 sur comptes autorisés avec mesures de délai, coût, qualité et abstention. Ne pas inscrire les clés dans le compte rendu.

**Résultat local.** 1 632 tests réussis, dont 27 nouveaux tests multifournisseurs. Dans Chrome avec un profil temporaire sans clé, sélection successive des quatre services, contrôle du champ masqué, refus local de la saisie vide Gemini et retour à Groq après actualisation. La persistance d’une clé valide et son exclusion des exports restent à vérifier en conditions réelles.

## Lot D · Conversation

Les tests Streamlit simulent les appels. Vérifier également sur la démo le clavier mobile, le retour en mode local au changement de fournisseur et la confirmation de l’aperçu public après exclusion. Les relances utilisent un lexique limité à la datation, aux restes, à la listériose, à la toxoplasmose, au tabac, à la fenêtre fertile et aux folates. Une relance reconnue sans sujet unique doit demander une précision localement. Les rendez-vous conservent leur autorisation dédiée.

## Lot E · Comparaison locale du 17 décembre 2026

Exécuter `python -m laboratoires.essai_enrichissement_corpus --lot E` et ajouter `--details` pour voir les identifiants ordonnés. Le même moteur compare le corpus figé de 40 passages et les 47 passages actifs. Les 14 questions ciblent les nouveaux identifiants, leur score initial nul est donc structurel. Cette mesure de recherche ne quantifie ni la qualité des réponses ni le gain sur des questions indépendantes.

| Mesure sur 191 questions | Avant | Après |
| --- | ---: | ---: |
| Toutes les cibles historiques retrouvées | 143/143 | 143/143 |
| Cible historique en premier | 133/143 | 133/143 |
| Questions historiques sans cible ayant des voisins | 29/31 | 29/31 |
| Nouvelles cibles retrouvées | 0/14 | 14/14 |
| Nouvelles cibles en premier | 0/14 | 13/14 |
| Nouveaux contrôles sans preuve ayant des voisins | 2/3 | 2/3 |

Aucun changement des listes ordonnées sur les 174 cas historiques. Le premier essai sans restriction thématique en modifiait 33. Un passage spécialisé exige désormais au moins un terme par groupe de son périmètre. Pour la première question de déclaration de référente, la validité arrive avant le délai de choix. Les deux extraits sont présents.

La chambre individuelle à Lyon ne dispose pas de prix local vérifié. Le barème de 2018 ne justifie aucun montant pour 2027. Les pourcentages contradictoires du forum et de la brochure restent indécidables. Les deux premiers cas remontent des voisins insuffisants, le dernier aucun extrait. Vérifier les abstentions en génération réelle avant publication. Voir le [registre et les décisions](AMELI_V2_2.md).

## Lot F · Rappels et courriels

Les 12 tests de `tests/test_notifications.py` couvrent la file SQLite temporaire, la vérification d’adresse et le retrait, les changements d’heure à Paris, le silence, les fiches sans date et archivées, la lecture, les déplacements, la révocation après restauration, la panne et l’expiration. Le transport SMTP est simulé. Le [guide technique](NOTIFICATIONS_V2_2.md) précise la procédure de qualification.

Restent ouverts le contrôle mobile hébergé et la réception réelle sur une boîte autorisée depuis un service indépendant navigateur fermé. Vérifier également l’annulation depuis une nouvelle session. Le push est reporté. Aucun canal distant activé sur la démo.

## Lot G · Recette transversale

**Base du candidat** · `461a501` sur `v2-2`, plus les modifications du lot G. [CI du lot F](https://github.com/learn-moore/NurtureAI/actions/runs/50143506494). CI réussie pour le lot F. [CI du lot G](https://github.com/learn-moore/NurtureAI/actions/runs/50147539788) réussie sur `475aaa5`. Les 149 tests ciblés de préfusion ont réussi.

- **Bilan local.** 1 648 tests réussis en 209,38 secondes dans le clone après correction du délai de démarrage. Aucun appel IA ni courriel réel.
- **Installation.** Clone local indépendant, Python 3.12 en environnement vierge, installation des dépendances et `pip check` réussis. Démarrage Streamlit sans secrets, contrôle de santé positif. Premier démarrage à froid au-delà du délai initial du test d’accueil. Délai du seul premier rendu porté à 20 secondes, sans changement des assertions.
- **Laboratoires.** Simulation PART-1 sans réseau, comparaison du lot E sur 191 questions. La commande historique du lot B reste disponible séparément.
- **Navigateur.** Chrome local, profil vierge, accueil à 1 440, 390 et 320 pixels sans débordement horizontal constaté. Le contrôle ne remplace pas un essai sur téléphone physique.
- **Import multiple.** Les six fichiers de `tests/fixtures` sont lus. Markdown et XLS admis, DOCX, PDF, PPTX et XLSX sans passage admissible. Activer uniquement le premier extrait Markdown avec la provenance fictive. La question « Où se retrouvent les ateliers Azur du livret de grossesse ? » affiche Magnolia et impose un accord ciblé. Après actualisation, zéro document, zéro extrait actif et aucune mention de Magnolia à la même question. Aucun envoi IA.
- **Rangement.** Quatre SVG identiques octet pour octet remplacés par leurs références au kit de 95 fichiers. L’aperçu autonome et les contrôles SVG utilisent ce kit. Conservation des illustrations, du thème actif, de la notice du kit, des corpus figés et des laboratoires historiques. Les exclusions des secrets, données locales, caches et fichiers de travail sont désormais partageables par Git. Vérification des chemins Markdown locaux et recherche ciblée de motifs de clés. Cela ne constitue pas un audit de confidentialité exhaustif.

### Retour arrière

En cas de régression bloquante, suspendre la diffusion et préparer la réversion de la fusion sur une branche de correction sans réécriture de main. Conserver les tags. Recontrôler CI, déploiement et lecture du profil V2.1. Sauvegarder séparément les exports V2.2 avant toute restauration. Ne pas écraser un profil de schéma 5 avec une ancienne version. Sur une instance équipée, suspendre aussi le planificateur et traiter les échéances en attente.
