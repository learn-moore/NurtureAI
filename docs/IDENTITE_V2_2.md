# Identité NurtureAI · Proposition V2.2

![Logo horizontal](../donnees/candidats/identite_v2_2/logos/nurtureai-horizontal-1200.png)

Le [kit complet](../donnees/candidats/identite_v2_2/) contient 83 fichiers identiques aux originaux du dossier fourni, hors métadonnées Finder. Les 29 SVG et 52 PNG sont accompagnés de la notice et du [thème](../donnees/candidats/identite_v2_2/streamlit/.streamlit/config.toml). Les quatre SVG du prototype V2.1 sont identiques aux variantes correspondantes. Conserver leurs chemins pour reproduire les essais. Aucun changement de thème actif à ce stade.

## Affectation des ressources

| Famille | Proposition | À éviter |
| --- | --- | --- |
| 21 logos | Logo horizontal dans la barre latérale ouverte, symbole quand elle est repliée. Version pour fond sombre sur vert profond, monochrome pour impression. SVG pour le redimensionnement, PNG 1200 ou 2400 pour documentation. | Répéter le titre sur chaque carte ou charger une police distante. Fraunces 600 est déjà vectorisée. |
| 19 icônes d’application | Favicon PNG 32, avatar 128 pour le chat. Réserver les grandes tailles, formats Apple et variantes maskable à un futur manifeste installable. | Confondre mise à disposition des icônes et installation effective d’une application. |
| 32 icônes d’interface | Huit pictogrammes en SVG vert sur crème ou crème sur vert profond. PNG verts 128 et 256 en repli. Utiliser dans les titres lorsque la navigation native ne prend pas en charge les images. | Supprimer le libellé, répéter le pictogramme dans chaque ligne ou remplacer les commandes natives par du HTML fragile. |
| 9 motifs | Bandeau discret sur l’accueil sans parcours. Tuile à faible densité sur une marge large. Fond 1920 pour présentation. | Motif derrière un texte, le calendrier, le chat ou les graphiques. |

## Planche des icônes

| Suivi | Calendrier | Rendez-vous | Assistant |
| --- | --- | --- | --- |
| ![Suivi](../donnees/candidats/identite_v2_2/icones-interface/vert/suivi-128.png) | ![Calendrier](../donnees/candidats/identite_v2_2/icones-interface/vert/calendrier-128.png) | ![Rendez-vous](../donnees/candidats/identite_v2_2/icones-interface/vert/rendez-vous-128.png) | ![Assistant](../donnees/candidats/identite_v2_2/icones-interface/vert/assistant-128.png) |
| Sources | Données | Export | Alerte |
| ![Sources](../donnees/candidats/identite_v2_2/icones-interface/vert/sources-128.png) | ![Données](../donnees/candidats/identite_v2_2/icones-interface/vert/donnees-128.png) | ![Export](../donnees/candidats/identite_v2_2/icones-interface/vert/export-128.png) | ![Alerte](../donnees/candidats/identite_v2_2/icones-interface/vert/alerte-128.png) |

![Bandeau végétal](../donnees/candidats/identite_v2_2/motif/motif-bandeau-1152.png)

## Intégration proposée

1. Tester en développement la section `[theme]` dans `.streamlit/config.toml`, sans toucher aux secrets. Fond crème #FBF6EF, surfaces sauge #DCEBE3, texte #1F2D28, police sans serif. Le texte courant atteint respectivement 13,34 et 11,63 de contraste. Le vert #357960 atteint 4,82 sur crème et 4,20 sur sauge. Sur sauge, préférer le vert profond #1F3D33 pour les petits libellés. Pêche #F2A488 réservé aux accents décoratifs.
2. Centraliser les chemins dans un module d’interface. Utiliser la configuration de page existante, puis le logo de navigation. Charger uniquement les variantes visibles. Conserver le rendu natif des messages d’urgence.
3. Maquetter deux accueils et une conversation avant généralisation. Sans parcours, deux choix directs sous le bandeau. Avec parcours, prochain événement et repère du jour en premier. Chat avec avatar, sources repliables et champ de saisie stable.
4. Décliner dans les autres pages, préserver les 43 illustrations, vérifier les états de focus, les erreurs, les contrastes et le mobile. Ne publier les fichiers du kit que si leur diffusion dans le dépôt public est souhaitée.
