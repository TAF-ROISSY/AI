# Neufvy Soap Race V25 — Tableau de bord intégré

Cette livraison ajoute un tableau de bord organisateur à l’application V24, sans modifier les règles de sécurité de la course.

## Démarrer

Node.js 20+ : `npm test`, puis `npm start`. Ouvrir `http://127.0.0.1:4173`.

Mode démo local uniquement par défaut. Ne pas exposer le serveur directement sur Internet. L’authentification, les permissions et le stockage JSON ne sont pas adaptés à un déploiement public sans durcissement.

## Ajouts

- API `GET /api/dashboard` réservée aux rôles direction, organisation, sécurité, finances et bénévoles.
- Indicateurs consolidés des inscriptions, véhicules, bénévoles, incidents, autorisations et budget.
- Vue de synthèse sur l’accueil, avec avertissement visible sur la non-homologation.
- Tests automatisés de calcul et de résilience aux données absentes.

## Limites

Le tableau de bord ne vaut pas validation d’une course réelle. Les dispositifs physiques de chronométrage, contrôles QR, synchronisation d’horloges, procédures de sécurité terrain, recette générale et déploiement AWS restent à réaliser.
