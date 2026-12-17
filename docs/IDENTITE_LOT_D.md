# NurtureAI · Identité visuelle des fiches de grossesse

## Proposition pour la V2.1

![Maquette de la fiche à 32 SA, bébé entier et médaillon des poumons](apercu-32-sa.png)

Cette maquette présente la direction visuelle. La prévisualisation Streamlit conserve ses composants natifs de sélection, de mesure et de consultation des sources. Les [43 dessins](serie-semaines.png) reprennent le fond crème et sauge des six modèles validés. Les détails de profil et de posture évoluent selon la période. Le comparatif est regroupé sur un fond sauge dans la prévisualisation. [Comparer les six fiches](echantillon-semaines.png).

Le kit fourni dans `NurtureAI_identite_visuelle` reste intact. Les quatre SVG du prototype V2.1 sont désormais lus dans le [kit commun](../donnees/candidats/identite_v2_2/). Le prototype se limite à la prévisualisation indépendante.

| Élément du kit | Usage proposé |
| --- | --- |
| `logos/nurtureai-horizontal-fond-sombre.svg` | Signature unique sur le bandeau vert. Le lettrage Fraunces 600 est déjà vectorisé. |
| `motif/motif-bandeau.svg` | Frise de feuilles en tête de la prévisualisation. Conserver une zone calme derrière les textes et les illustrations. |
| `icones-interface/vert/suivi.svg` | Pousse à côté du repère en SA et des jours couverts. |
| `icones-interface/vert/sources.svg` | Livre à côté des références. Le libellé reste visible sans l’icône. |

Palette du kit. Vert pousse `#357960` pour les accents, vert profond `#1F3D33` pour les libellés, sauge `#DCEBE3` pour les repères, pêche `#F2A488` pour le dessin, crème `#FBF6EF` pour le fond. Le texte courant du thème proposé est `#1F2D28`. Conserver le pêche en décoration. Ne pas répéter le logo dans chaque fiche une fois le bandeau intégré à l’application.

## Règles d’illustration à confirmer

- Montrer le corps entier quand le stade de développement le permet. Conserver les divisions cellulaires à 3 SA et la forme embryonnaire aux premiers stades. Ne pas anticiper une silhouette de fin de grossesse.
- Garder le détail en médaillon pour un point pédagogique précis. À 32 SA, le trait relie le thorax au schéma des poumons. La mesure concerne toujours le corps entier.
- Réserver la colonne droite au comparatif, avec axe et dimension écrits. Les illustrations ne représentent pas une échelle commune. Prévoir une vérification métier des proportions et de la datation avant diffusion.

## Intégration envisagée en V3

1. Installer le thème de `streamlit/.streamlit/config.toml` après revue des contrastes, des graphiques et des composants. Tester les variations de largeur avant déploiement.
2. Choisir le logo horizontal selon le fond, le symbole pour la barre réduite et la variante monochrome pour les exports. Vérifier la lisibilité du favicon. Réserver l’avatar pêche à l’assistant et les icônes maskables aux usages compatibles.
3. Décliner les huit icônes de navigation en vert ou crème selon le fond. Toujours conserver les libellés. Employer la tuile ou le fond de feuilles sur les espaces d’accueil et limiter les motifs dans les pages de lecture.
4. Regrouper les ressources validées dans un répertoire commun et supprimer les doublons de prévisualisation.
