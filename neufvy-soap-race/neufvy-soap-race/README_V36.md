# V36 — PC COURSE multi-écrans et bénévole mono-écran

- `/pc-course.html` : 4 vues indépendantes (vue générale, tous secteurs, chronométrage, radio/incidents) ouvrables sur plusieurs moniteurs. Les deux PC départ et arrivée ont une supervision globale. Actualisation toutes les 3 secondes.
- `/benevole.html` : écran unique, limité au checkpoint affecté côté serveur ; STOP rouge, passage vert si pas de blocage rouge.
- `/api/course/console` : API sécurisée et filtrée par rôle, aucune fuite des autres secteurs vers le bénévole.
- Une demande rouge ferme la piste ; le volontaire ne peut pas rétablir le vert après rouge. La direction/sécurité doit vérifier physiquement et rouvrir séparément.
- Accès uniquement en mode authentifié. Aucune transmission audio collective ajoutée dans cette livraison.
- Les différents moniteurs doivent disposer d'une session autorisée ; le jeton reste en mémoire et n'est pas placé dans l'URL.
- Pas d'autorisation de départ automatique, de validation matérielle, ni de déploiement AWS.
