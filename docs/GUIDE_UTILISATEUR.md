### Premiers pas

**Commencer ou reprendre.** Depuis Accueil, démarrez un projet de conception ou un suivi de grossesse. Si un parcours est actif, ouvrez Mon suivi pour consulter ou modifier ses repères. Pour un calcul ponctuel, utilisez Outils de simulation.

**Bébé semaine par semaine.** Avec un parcours grossesse actif, ouvrez le guide depuis le menu pour parcourir les 43 fiches de 0 à 42 semaines d’aménorrhée (SA). Quand votre grossesse est datée, le guide s’ouvre sur la semaine estimée. Après avoir exploré une autre fiche, choisissez « Revenir à ma semaine ». La consultation libre ne modifie aucun repère. Les dessins ont des échelles différentes. Comparez les dimensions écrites.

**Retrouver une fiche.** Dans Calendrier, choisissez le parcours et le mois. Le cadre marque aujourd’hui, le trait les jours passés. Sélectionnez une date avec rendez-vous ou ouvrez la fiche dans la liste du mois. Les archives restent consultables en lecture seule.

**Poser une question.** Dans Assistant, posez une question générale sans donnée personnelle. Lisez les extraits de l’aperçu avant d’autoriser l’envoi à Groq. Votre accord couvre jusqu’à quatre appels à Groq pour orienter la question, générer la réponse puis vérifier les affirmations et les demandes oubliées. Le quatrième appel éventuel répète uniquement le contrôle sur les mêmes données si son format est invalide ou incohérent et que le quota le permet. Une réponse partielle indique les limites du contrôle. Vous pouvez signaler une réponse incomplète en choisissant un thème et un motif. Ce retour reste dans la session. Consultez les sources et adressez-vous à un professionnel pour votre situation personnelle.

### Utiliser mes documents dans l’assistant

1. Ouvrez **Assistant → Mes documents**. Déposez jusqu’à huit fichiers de 5 Mo chacun. Les formats acceptés sont PDF avec texte, DOCX, PPTX, XLSX, XLS et Markdown UTF-8. Utilisez des documents généraux dont vous connaissez la provenance et les droits. Évitez les dossiers médicaux individuels.
2. Lisez les passages proposés. L’analyse par mots-clés écarte certains contenus hors sujet ou sensibles. Elle peut aussi manquer des passages utiles. Vérifiez le contexte, les chiffres, la date et l’absence de données personnelles.
3. Renseignez la provenance, cochez les extraits utiles et choisissez **Valider la sélection**. Posez ensuite votre question. L’import et la relecture fonctionnent sans clé Groq.
4. Si la recherche retient un extrait privé, vérifiez son contenu avant d’autoriser l’envoi à Groq. Les sources de la réponse permettent de retrouver le passage dans votre fichier.
5. Pour désactiver un extrait, décochez-le puis validez. **Retirer le document** efface tous ses passages de la bibliothèque. Les données déjà transmises à Groq ne peuvent pas être rappelées.

Dans les documents Markdown, les titres et les numéros de ligne permettent de retrouver les passages. Les blocs de code sont écartés. Pour Excel, vérifiez les valeurs enregistrées dans le fichier, car les formules ne sont pas recalculées.

La bibliothèque est propre à la session Streamlit. Elle disparaît lors d’une nouvelle session ou du remplacement du profil. Gardez vos originaux. Les sauvegardes et exports du profil ne contiennent pas cette bibliothèque.

### Obtenir une clé Groq

1. Connectez-vous ou créez un compte sur la [console Groq](https://console.groq.com/keys).
2. Dans **API Keys**, créez une clé, donnez-lui un nom et copiez-la.
3. Revenez dans le menu latéral de NurtureAI. Ouvrez **Clé Groq**, collez la clé dans le champ masqué puis choisissez **Vérifier et utiliser**.

La vérification contacte Groq. La clé personnelle sert à l’assistant et à la préparation assistée des rendez-vous. La configuration de la démo peut aussi fournir une clé. Les fonctions de suivi restent accessibles sans clé personnelle.

Laissez **Mémoriser sur ce navigateur** décoché sur un appareil partagé. Si vous cochez cette option, la clé est enregistrée sans chiffrement sur ce navigateur. **Retirer ma clé** la retire de NurtureAI. Pour la révoquer chez Groq, utilisez la console. Ne la collez jamais dans le chat.

En cas de quota atteint, consultez le délai dans **Clé Groq** puis réessayez manuellement après ce délai. [Guide officiel Groq](https://console.groq.com/docs/quickstart)

### Conserver ses données

Le profil est lié au navigateur. Vérifiez la sauvegarde dans **Mes données** et exportez votre profil avant de changer de navigateur ou d’effacer les données du site.
