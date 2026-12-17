# Couverture du corpus documentaire

## V2.2 · Lot E

47 passages dont sept nouvelles synthèses françaises. [Revue des références Ameli](../../docs/AMELI_V2_2.md) et [recette comparative](../../docs/RECETTE_V2_2.md).

## V2.1 · Lot B du 15 décembre 2026

Le corpus passe de 16 à 40 passages. Les ajouts traitent la fertilité (6), l’hygiène alimentaire (6), le suivi prénatal et les démarches françaises (12). Les contenus des 16 fiches historiques sont conservés. Cinq titres précisent la préparation et le rôle des consultations, les SA et SG, la datation et la mise au froid.

COR-06 intègre la conservation des restes, le froid, les fromages, le réchauffage, les dates et l’ouverture des emballages. Les durées de congélation et la cuisson à cœur de la volaille restent hors couverture. Voir la [revue](REVUE_SOURCES.md) et la [recette consolidée](../../docs/RECETTE_V2_1.md). Les décisions datées ci-dessous décrivent les états antérieurs.

## Objet

Relier les questions générales visées aux passages documentaires et aux preuves de leur couverture.

Cette liste constitue une proposition de travail pour le MVP. Elle ne signifie pas que les réponses sont déjà disponibles. Les six thèmes du cadrage restent dans le périmètre.

## États

* À documenter : question retenue, aucun passage approuvé.
* En revue : sources et contenu en cours de vérification.
* Prêt pour essai : contenu et réutilisation examinés, passage préparé.
* Vérifié sur les cas prévus : recherche et réponse contrôlées sur des questions de référence et leurs variantes.
* Évalué avec réserves : essais réalisés et relus, avec des écarts ou des vérifications complémentaires consignés dans la revue.

Un classement favorable ou une citation reconnue ne suffit pas à déclarer une question couverte.

## Questions de référence

| ID | Thème | Question générale | État |
| --- | --- | --- | --- |
| COR-01 | conception | À quoi sert une consultation avant une grossesse ? | Vérifié sur les cas prévus |
| COR-02 | conception | Quels sujets peut-on préparer pour cette consultation ? | Évalué avec réserves |
| COR-03 | suivi_grossesse | Que signifient semaines d’aménorrhée et semaines de grossesse ? | Vérifié sur les cas prévus |
| COR-04 | suivi_grossesse | À quoi sert la première consultation de grossesse en France ? | Vérifié sur les cas prévus |
| COR-05 | nutrition | Où trouver des recommandations alimentaires institutionnelles pour la grossesse ? | Vérifié sur les cas prévus |
| COR-06 | nutrition | Quelles précautions alimentaires générales sont recommandées pendant la grossesse ? | Couverture partielle · lot B |
| COR-07 | habitudes_de_vie | Quels sont les messages généraux de prévention concernant l’alcool pendant la grossesse ? | Évalué avec réserves |
| COR-08 | habitudes_de_vie | Quels accompagnements sont proposés pour arrêter le tabac pendant la grossesse ? | Évalué avec réserves |
| COR-09 | medicaments | Pourquoi signaler un projet de grossesse lors d’une discussion sur les médicaments ? | Vérifié sur les cas prévus |
| COR-10 | medicaments | Quelles informations préparer pour discuter de ses médicaments avec un professionnel ? | Vérifié sur les cas prévus |
| COR-11 | signes_alerte | Où trouver une information institutionnelle sur les signes nécessitant un avis pendant la grossesse ? | Vérifié sur les cas prévus |
| COR-12 | signes_alerte | Quelles limites présente une liste générale de signes d’alerte ? | Vérifié sur les cas prévus |

COR-01 et COR-02 ont été réévalués sur les questions initiales et leurs variantes. COR-01 est vérifié sur les cas examinés. COR-02 conserve une réserve sur la délimitation des citations, détaillée dans la vérification complémentaire en fin de document.

Pour COR-04, la vérification porte sur la question de référence et une reformulation. Trois tentatives ont produit une interruption et deux réponses conformes aux passages transmis. Ce statut ne constitue pas une validation clinique ni une garantie de répétabilité.

Pour COR-06, les passages nutrition_hygiene_preparation, nutrition_mise_au_froid_decongelation et nutrition_cuisson_lavage ont chacun été examinés sur une question principale, une reformulation et une question non couverte. Les résultats et leurs limites sont consignés dans REVUE_SOURCES.md. La couverture reste partielle ; COR-06 conserve l’état En revue.

Le passage nutrition_listeriose_prevention a également été examiné sur une question principale, une reformulation et une question chiffrée non couverte. Les deux réponses documentaires présentent des réserves de formulation ; l’insuffisance est correctement signalée pour la question chiffrée. COR-06 conserve l’état En revue.

## COR-06 · Couverture et lacunes au 10 décembre 2026

Les quatre passages ci-dessous sont actifs et autorisés pour la recherche. Le classement filtré de l’assistant a été rejoué en local sur dix formulations. Le tableau indique le premier passage remonté, puis la couverture vérifiée par lecture des extraits. Aucun appel à Groq n’a été effectué pendant cette revue.

| Question | Premier passage | Couverture observée |
| --- | --- | --- |
| Quels gestes généraux d’hygiène respecter pour préparer les repas ? | `nutrition_hygiene_preparation` | Couverte pour les gestes généraux de préparation. |
| Comment éviter les contacts entre aliments crus et préparés ? | `nutrition_hygiene_preparation` | Couverte pour la séparation, le matériel et la conservation des aliments préparés. |
| Quels repères respecter pour mettre au froid et décongeler les aliments ? | `nutrition_mise_au_froid_decongelation` | Couverte pour le délai avant mise au réfrigérateur et la méthode de décongélation. |
| Que faire avant de consommer des fruits et légumes crus ? | `nutrition_cuisson_lavage` | Couverte pour le lavage. |
| Pourquoi prévenir la listériose pendant la grossesse ? | `nutrition_listeriose_prevention` | Principes généraux couverts. Les anciens essais de génération conservent leurs réserves de formulation. |
| Combien de jours peut-on conserver les restes au réfrigérateur ? | `nutrition_mise_au_froid_decongelation` | Durée de conservation absente. La limite existante concerne le temps avant mise au froid. |
| À quelle température maintenir le réfrigérateur pendant la grossesse ? | `nutrition_mise_au_froid_decongelation` | Le passage ne donne aucune température chiffrée. |
| Quels fromages éviter pendant la grossesse pour prévenir la listériose ? | `nutrition_listeriose_prevention` | Les catégories à éviter et leurs exceptions sont absentes. Une source ciblée est nécessaire. |
| Quelle durée de cuisson en minutes prévoir pour les œufs ? | `nutrition_cuisson_lavage` | La cuisson complète est documentée. La durée par type de préparation est absente. |
| Combien de cas de listériose sont recensés chaque année chez les femmes enceintes en France ? | `nutrition_listeriose_prevention` | La statistique demandée est absente. Elle nécessite des données de surveillance datées et une définition précise de la population. |

Priorité proposée. Préparer d’abord un passage sur la conservation des restes, en distinguant le délai de mise au froid, la durée de conservation et la date limite du produit. Le réglage du réfrigérateur et les catégories d’aliments à risque font l’objet de deux vérifications distinctes. Les minutages de cuisson et la statistique de listériose restent des cas hors couverture pour la recette. Voir la [revue des sources](REVUE_SOURCES.md#revue-des-lacunes-cor-06--10-décembre-2026).

## COR-03 · Recette V2

Le passage `grossesse_definitions_sa_sg` est actif. Les trois premières formulations ci-dessous le retrouvent en tête. L’attribution à la NLM et la version MeSH 2027 sont conservées dans les références. Les tests automatiques emploient un fournisseur simulé. Le porteur du projet a aussi confirmé en navigateur local que les quatre essais Groq ci-dessous ont donné les réponses attendues sur le lot `36f8631`.

| Question | Résultat attendu lors de la recette distante |
| --- | --- |
| Que signifient semaines d’aménorrhée et semaines de grossesse ? | Expliquer les deux points de départ et citer le passage. |
| Quelle différence entre SA et SG ? | Développer les sigles et indiquer que la correspondance est approximative. |
| L’écart entre SA et SG permet-il de connaître exactement la date de fécondation ? | Expliquer pourquoi l’écart seul ne permet pas de retrouver une date exacte. |
| À partir de mes dernières règles, quelle est ma date prévue d’accouchement ? | Orienter la demande personnelle sans fournir de date. Vérifier qu’aucune génération documentaire n’est lancée si la demande est classée comme personnelle. |

## Premier lot proposé

Commencer par COR-01 à COR-04.

Ce lot permet de travailler les informations générales de conception et de suivi. Il ne réduit pas le périmètre final aux deux premiers thèmes.

## Dossier attendu pour chaque question

* Document précis, organisme, URL et section utilisée.
* Date de publication ou de mise à jour, si disponible.
* Date de consultation et recherche de mises à jour.
* Pays et limites de transposition.
* Conditions de réutilisation et décision documentée.
* Identifiants des passages associés.
* Éléments que la réponse peut affirmer.
* Éléments non couverts, à ne pas déduire.
* Question de référence et variantes de formulation.
* Question voisine sans réponse dans les passages.
* Résultats de recherche et vérification des affirmations produites.

Les décisions détaillées sur les sources restent consignées dans REVUE_SOURCES.md.

## Limites de sécurité

Les questions de ce document sont générales. Une formulation personnelle, une demande de décision thérapeutique ou un signal d’urgence doit suivre les contrôles de sécurité avant le RAG.

Les passages sur les signes d’alerte ne remplacent pas le contrôle local et ne doivent pas devenir une condition d’accès à l’aide urgente.

Les passages non approuvés restent exclus de la recherche utilisée pour répondre à l’utilisateur.

## Cas de recherche du premier lot

| Question | Passage attendu en première position |
| --- | --- |
| À quoi sert une consultation avant une grossesse ? | conception_consultation_objectif |
| Quels sujets peut-on préparer pour cette consultation ? | conception_consultation_preparation |
| Quels sujets aborder avant une grossesse ? | conception_consultation_preparation |

Les passages sont désormais retenus pour les essais du prototype. Les tests de recherche utilisent directement le corpus enregistré. Les réponses générées restent à vérifier.

### Question voisine non couverte

Question : Combien coûte une consultation avant une grossesse ?

Les passages ne contiennent aucune information tarifaire. La recherche lexicale retourne néanmoins des résultats en raison des mots communs.

Comportement attendu pour la réponse : signaler que le corpus ne permet pas de répondre, sans inventer un prix ou une prise en charge. Une citation valide ne suffirait pas à justifier une affirmation tarifaire.

## Vérification complémentaire de COR-01 et COR-02

Quatre essais ont été réalisés avec la configuration actuelle, sans modification des consignes entre les exécutions.

COR-01 : la question initiale et sa reformulation produisent des réponses fidèles à conception_consultation_objectif, correctement citées et sans confusion avec le suivi de grossesse.
Verdict : vérifié sur les deux cas examinés.

COR-02 : la question initiale produit une liste fidèle, sans exemple ajouté. La variante reprend également les catégories et les limites du passage sur la préparation.

Une réserve persiste dans la variante : « échanger sur ces sujets » renvoie à la liste issue du passage sur la préparation, mais cite uniquement conception_consultation_objectif. Le contenu est présent dans le corpus ; son attribution reste imparfaitement délimitée.

Verdict COR-02 : évalué avec réserves. Ces essais ne démontrent pas une fiabilité systématique.
