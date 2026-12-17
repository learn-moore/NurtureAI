# Notifications et rappels · V2.2

## Dans l’application

Le panneau **Notifications** propose deux options indépendantes et désactivées par défaut. Les réglages, les rappels lus et les suggestions restent dans la session. Ils disparaissent après rechargement complet. Un fragment Streamlit réévalue le panneau chaque minute tant que la session fonctionne. Un onglet suspendu peut retarder l’affichage. Les rappels échus restent consultables jusqu’à la fin du jour de la fiche. Une notification neutre apparaît une fois par échéance dans la session. Les fiches archivées, non datées ou passées sont exclues.

Les fiches indiquent une date. L’heure choisie désigne le rappel. Par défaut, la veille à 9 h à Paris, avec silence de 21 h à 8 h. Un horaire inexistant passe à la première minute disponible, un horaire double utilise la première occurrence. Le silence décale le rappel à la reprise. Un décalage après le jour de la fiche supprime cette échéance. Les suggestions locales tiennent compte de la présence de notes et de questions. Aucun appel IA.

## Courriel facultatif sur instance autonome

Le canal est désactivé sans configuration. L’application et le processus planifié utilisent le même fichier SQLite sur un disque local persistant. Ce montage nécessite un hébergement administré. Il ne fonctionne pas sur la démo Community Cloud. Aucun envoi réel ni déploiement n’a été réalisé pendant la recette locale.

1. Créer un répertoire privé hors dépôt, accessible au seul compte de service, sur volume chiffré. Utiliser un masque de création 077. Restreindre l’accès à l’instance pendant la qualification.
2. Fournir aux deux processus les variables d’environnement `RAPPELS_BASE` (chemin absolu du fichier SQLite), `RAPPELS_SMTP` (hôte SMTP avec TLS implicite, port 465), `RAPPELS_COMPTE` (adresse expéditrice et identifiant), `RAPPELS_SECRET` (secret dédié). Garder ces valeurs hors du dépôt et des journaux.
3. Depuis la racine du projet, programmer chaque minute avec le même environnement Python et les mêmes secrets la commande suivante.

```bash
.venv/bin/python -m nurtureai.rappels.courriel
```

4. Sur une boîte d’essai autorisée, vérifier le code, la programmation explicite, l’arrivée d’un message neutre navigateur fermé, le retrait et la purge. Surveiller les échecs du planificateur et le dernier passage indiqué dans l’interface. Une acceptation SMTP ne garantit pas la livraison.

### Cycle de vie

- L’adresse reçoit un code à huit chiffres, limité à cinq tentatives et dix minutes. L’empreinte est calculée avec une clé serveur. Délai de deux minutes entre demandes pour un code en cours et plafond de 50 codes simultanés. Avant ouverture publique, ajouter une limitation des abus en amont et surveiller les volumes.
- Valider le code révoque les anciennes échéances de cette adresse. Le bouton de programmation active uniquement les courriels. Un jeton aléatoire lie la session à la file. Le profil, les dates de cycle, les tests, les titres et les notes restent absents de la file. L’adresse et les horaires restent des données sensibles.
- Les changements effectués pendant cette session remplacent la planification. Au maximum 100 échéances futures sur 366 jours. Une échéance réservée au traitement n’est plus modifiable. Le processus réserve avant envoi et ne réessaie pas automatiquement en cas de panne. Un arrêt brutal peut donc perdre un message. Tout retard de cinq minutes ou plus expire.
- La fermeture du navigateur conserve la file. Une nouvelle session ne retrouve pas le jeton et ne synchronise pas une ancienne file. **Après rechargement ou perte du navigateur, revérifier la même adresse avant de modifier les rendez-vous** afin d’annuler les anciens rappels. Reprogrammer explicitement si nécessaire. Une adresse vérifiée correspond à une seule programmation.
- Une restauration, un import ou un effacement annule la file connue de la session lorsque le stockage est accessible. En cas d’échec ou de jeton perdu, reprendre la procédure par code depuis une autre session. Aucun export ne contient l’abonnement. Le désabonnement supprime l’adresse et la file liées au jeton. Nettoyage à chaque passage du service, après 30 minutes sans programmation ou 24 heures après la dernière échéance, au plus tard selon la dernière synchronisation. Les messages déjà transmis au serveur SMTP ne peuvent être rappelés.

## Étude du push web

**Décision pour Community Cloud · report.** [Streamlit documente la veille](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) après douze heures sans trafic. Une session Python ne garantit donc pas un déclenchement autonome. Un minuteur dans l’onglet ne couvre pas non plus sa fermeture.

Le [push web](https://developer.mozilla.org/en-US/docs/Web/API/Push_API) exige une permission volontaire, un abonnement et un service worker. [L’enregistrement du worker](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerContainer/register) dépend de l’origine HTTPS, du type MIME JavaScript et de la portée autorisée. Le projet ne maîtrise pas aujourd’hui ces paramètres à la racine de l’application hébergée. Un composant embarqué ne garantit pas cette portée. Sur iPhone et iPad, [WebKit décrit le parcours depuis l’écran d’accueil](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/).

Pour une version ultérieure, héberger une application web installable sous une origine maîtrisée, avec manifeste, worker, service de planification et clés VAPID. Gérer séparément le consentement, le refus, la rotation des abonnements et la purge des points de terminaison expirés. Tester ordinateur, Android et iOS, navigateur fermé et téléphone verrouillé. Aucun abonnement push ni demande de permission dans cette version.
