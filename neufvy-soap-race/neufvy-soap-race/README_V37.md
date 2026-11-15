# V37 — LIVE SHOW

Écran spectateurs `/live.html`, API publique en lecture seule `/api/public/live`, présentation d’équipes avec médias HTTPS approuvés, chronomètre estimatif basé sur horodatage serveur, point intermédiaire saisi par poste habilité, classement provisoire et officiel.

## Commandes d'administration
POST `/api/action/live/team` : `{number,name,category,pilot,description,photo,video,consent:true}` (direction/organisation). Photo et vidéo HTTPS avec extension prise en charge. Consentement obligatoire pour données personnelles et médias.
POST `/api/action/live/upcoming` : `{id}` (direction/départ), uniquement passage autorisé.
POST `/api/action/timing/intermediate` : `{id}` (direction/technique), uniquement passage EN_PISTE, un seul point intermédiaire par passage.

Les appels d'administration utilisent l'authentification existante. L'API publique ne fournit aucun secret, contrôle de sécurité, incident nominatif ou donnée de contact. La mesure intermédiaire est **manuelle côté serveur** et non un capteur synchronisé; l'affichage du chrono est **indicatif** et dépend de la précision des horodatages serveur. Aucun départ automatique. Pas de streaming vidéo uploadé ni de serveur audio SFU. Le navigateur doit pouvoir accéder aux médias HTTPS configurés. Les données sont locales dans `data/demo.json` et ne sont pas prêtes pour la production.
