# NurtureAI · Bilan après la V2.2.0

17 décembre 2026 · [Release stable](https://github.com/learn-moore/NurtureAI/releases/tag/v2.2.0) · [Recette](RECETTE_V2_2.md) · [Kanban clôturé](CADRAGE_V2_2.md)

Le commit de clôture documentaire `f5a79e52` a passé la CI. Il modifie quatre fichiers Markdown et laisse le tag sur la fusion `ac08f2a1`.

## Décision proposée

Conserver le suivi utilisable sans clé et la recherche locale. Avant d’élargir les envois de données ou de modifier l’hébergement, fiabiliser les parcours critiques et les intégrations réelles. Le besoin d’un service externe concerne d’abord les rappels hors session. Il ne justifie pas à lui seul de déplacer tout le profil sur un serveur.

## Acquis à préserver

| Domaine | Capacité actuelle | Preuve et limite |
| --- | --- | --- |
| Suivi | Parcours conception et grossesse, historique, simulations, journal LH, calendrier, rendez-vous et 43 fiches de 0 à 42 SA | Le test LH fictif persiste après actualisation et dans l’export hébergé. Les estimations restent indicatives. |
| Données | [Lecture des schémas 1 à 5](../nurtureai/stockage/persistance.py), exports et sauvegarde navigateur | Les exports avec LH utilisent le schéma 5. Conserver un export antérieur pour revenir à une ancienne version. |
| Assistant | Quatre fournisseurs, aperçu local, envoi direct facultatif, urgence explicite traitée localement, contrôle des citations et audit | Les relances reconnaissent sept thèmes. Les simulations vérifient les échanges techniques. La fidélité de chaque modèle réel reste à mesurer. |
| Corpus | 47 passages. Six formats de documents privés | Sur 191 questions, les 174 classements historiques sont inchangés. Les 14 cibles ajoutées sont retrouvées, 13 au premier rang. Les trois contrôles sans preuve ne démontrent pas une abstention du modèle. |
| Interface | Kit graphique commun, guide intégré, outils indépendants, rappels et suggestions | Vérifications Chrome et émulation mobile. Rappels intégrés limités à une session ouverte. |
| Livraison | 1 648 tests locaux, installation propre et CI sur la fusion et le tag | [Fusion](https://github.com/learn-moore/NurtureAI/actions/runs/50157584256) · [Tag](https://github.com/learn-moore/NurtureAI/actions/runs/50159651525) · [Clôture documentaire](https://github.com/learn-moore/NurtureAI/actions/runs/50161588997) |

## Dette technique et critères de résolution

Les priorités ci-dessous sont des recommandations pour la suite. Elles ne rouvrent pas les lots clôturés.

| Priorité | Constat et impact | Action et résultat vérifiable |
| --- | --- | --- |
| 1 · Confidentialité | La [mémorisation Groq](../nurtureai/stockage/stockage_cle_groq.py) est facultative et sans chiffrement. Le profil et les exports peuvent contenir des données sensibles. | Réexaminer la persistance des clés avant de l’étendre. Vérifier sur navigateur partagé le retrait, l’effacement complet et l’absence de clés dans les exports, journaux et messages. |
| 1 · Contrôles IA | Les accès et formats de réponse dépendent des modèles. Un accès au catalogue ne garantit pas une génération valide. | Réutiliser C3 et D3 sur comptes d’essai autorisés avec données fictives. Relever modèle, coût, latence, citations, refus, abstentions et erreurs. Vérifier séparément le blocage local sans réseau. Aucun transfert automatique vers un autre service. |
| 1 · Continuité des données | L’export antérieur reste nécessaire pour un retour arrière. Les contrôles de restauration et de concurrence entre onglets sont partiels sur la démo. | Automatiser un aller-retour export, import, changement de parcours et réouverture avec deux onglets. Comparer les fiches et le journal LH et détecter tout écrasement silencieux. |
| 1 · Avant activation du courriel | La [file SQLite](../nurtureai/rappels/courriel.py) dépend d’un disque persistant et d’une tâche indépendante. Après perte du jeton de session, une ancienne programmation peut survivre à une modification locale. | Garder le canal désactivé sur la démo. Vérifier la révocation depuis une autre session, le déplacement, la panne et la réception navigateur fermé avant tout pilote. Documenter les messages perdus après interruption et les limites anti-abus. |
| 2 · Séparation des responsabilités | [Mon suivi](../ecrans/mon_suivi.py) regroupe 1 065 lignes et [l’interface assistant](../nurtureai/interface/assistant.py) 839. Plusieurs noms de paramètres et exceptions restent spécifiques à Groq malgré les quatre fournisseurs. | Extraire séparément l’état conversationnel et la préparation des rendez-vous. Introduire des erreurs communes aux adaptateurs et conserver les anciens points d’entrée requis par les laboratoires. Rejouer les tests des quatre fournisseurs à chaque extraction. |
| 2 · Recette reproductible | Les tests Streamlit couvrent de nombreux cas mais le navigateur hébergé reste contrôlé manuellement. Le fichier principal de tests de l’application compte 3 978 lignes. | Regrouper les scénarios par parcours. Automatiser en priorité l’import des six formats, l’effacement de Magnolia, le changement de fournisseur, le clavier et le zoom à 200 %. Compléter sur téléphone physique. |
| 2 · Sources | Les références Ameli sont partielles. Les règles lexicales sont sensibles aux formulations nouvelles. | Maintenir le [registre](AMELI_V2_2.md), les dates et droits. Tester un échantillon inédit, dont les questions sans preuve. Mesurer séparément la recherche et la qualité des réponses. |
| 2 · Version affichée | Le pied de page du tag indique encore « V2.2 en développement ». Le contrôle hébergé ne fournit pas le SHA. | Centraliser la version et afficher la révision lorsqu’elle est fournie au déploiement. Vérifier la concordance entre écran, tag et notes lors de la prochaine livraison. |

## Ordre de travail recommandé

1. **Sécuriser les usages actuels.** Prioriser les essais de confidentialité, de restauration et de sécurité de l’assistant. Utiliser la matrice existante et éviter la multiplication de laboratoires.
2. **Simplifier sans modifier les fonctionnalités.** Séparer les responsabilités dans les écrans et les adaptateurs, puis renforcer les scénarios navigateur.
3. **Décider de l’hébergement selon le besoin.** Si les rappels hors session deviennent prioritaires, qualifier un service autonome avec données minimales. Évaluer ensuite une application web installable pour le push. [Étude de faisabilité](NOTIFICATIONS_V2_2.md)

Le push, la synchronisation entre appareils et une éventuelle migration hors Streamlit sont des choix de produit à arbitrer séparément. Aucun de ces chantiers n’est engagé par ce bilan.
