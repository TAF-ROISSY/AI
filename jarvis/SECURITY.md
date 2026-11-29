# Sécurité

Les routes de modèles déclarent les univers qu'elles sont autorisées à traiter. L'intégration doit sélectionner l'univers depuis l'identité authentifiée et vérifier les droits côté serveur. Les bibliothèques n'authentifient aucune requête. Utiliser des fichiers distincts par environnement et protéger leur volume et leurs sauvegardes par chiffrement et droits d'accès.

Les actions sensibles requièrent une validation indépendante de la voix et du contenu généré. Les connecteurs de recette doivent rester limités aux permissions nécessaires. Le client historique conserve des mécanismes de clés navigateur décrits dans le README. Leur migration dépend de l'authentification serveur.

Le client refuse les API distantes hors HTTPS et les redirections sur les appels JARVIS. HTTP reste disponible pour `localhost`, `127.0.0.1` et `[::1]` en recette. English Co-Pilot ne fournit plus automatiquement sa clé Claude. Sur une installation sans préférence enregistrée, le partage des résumés personnels est désactivé. Une clé Claude dédiée saisie manuellement dans les réglages reste conservée côté client. Préférer le coffre du serveur privé lorsqu'il sera raccordé.
