# Recette du candidat NurtureAI V2.1

Recette locale effectuée le 9 décembre 2026 sur `35319cc`, branche `v2-1-accueil`, avec des profils et des rendez-vous fictifs. La [recette V2.0.0](RECETTE_V2.md) documente la version de référence.

## Vérifications automatisées

La suite `python -m pytest -q` a donné **1 240 tests réussis**. Elle couvre notamment l’import et la sauvegarde, le filtrage du calendrier par parcours, le choix exact d’une fiche, l’accès en lecture seule aux fiches archivées et l’indépendance des outils de simulation vis-à-vis du profil.

## Vérifications en navigateur

Les scénarios suivants ont été rejoués dans Chrome local sur une fenêtre de 390 × 844 px. Chaque scénario a utilisé un profil Chrome temporaire.

| Scénario | Résultat observé |
| --- | --- |
| Démarrer et reprendre un suivi · CA-01, CA-02, CA-25 | Les deux boutons sont visibles sans défilement. Dans deux sessions distinctes, la touche Entrée démarre le suivi sélectionné, conception ou grossesse. Après sauvegarde et rechargement, l’accueil permet de reprendre le parcours restauré. |
| Créer une fiche | Avec un parcours actif, « Nouveau rendez-vous » ouvre le formulaire. Une troisième fiche fictive s’ajoute à la liste et la création est confirmée. |
| Consulter une fiche depuis le calendrier · EF-04 | Deux rendez-vous du même jour et du même type apparaissent séparément. Depuis la liste, la deuxième fiche s’ouvre dépliée dans Mes rendez-vous avec sa propre note. Dans la grille, le clic filtre sur ce jour et le retour au mois rétablit les trois fiches. |
| Ouvrir le prochain rendez-vous depuis l’accueil | Après rechargement, le raccourci ouvre la première fiche du jour et sa note dans Mes rendez-vous. |
| Consulter l’origine d’un suivi repris · CA-11 | « Repris depuis le parcours 1 » ouvre l’archive et la note du rendez-vous en lecture seule. La sauvegarde du profil fictif reste identique après consultation. |
| Accéder aux outils de simulation · RM-04 | Mon suivi ouvre le parcours actif. L’entrée du menu latéral ouvre les outils et le simulateur d’ovulation affiche le diagramme avec le marqueur en étoile. |

## Décision de publication

La recette locale du candidat est terminée. Les appels réels à Groq et les contrôles de l’instance publique restent à effectuer si le porteur du projet décide de publier.

Après mise en ligne, relever le commit déployé. Avec un profil fictif vierge, vérifier l’accueil, le choix de parcours et la restauration après rechargement. Ouvrir une fiche depuis le calendrier et vérifier une réponse documentaire citée avec une configuration Groq valide. Consigner les résultats et le commit effectivement vérifié.
