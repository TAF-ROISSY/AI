# V41 — Diagnostics chronométrage

Ajout de `timing-diagnostics.js` et de la route `GET /api/timing/diagnostics`.

- Accès uniquement en mode authentifié, rôles direction, sécurité, technique, départ, arrivée.
- Contrôles non destructifs : configuration et secours des stations, duplications d'événements, ordre des temps départ/intermédiaire/arrivée.
- Résultats consultatifs seulement : aucune autorisation de départ, aucune certification de temps, aucune modification des données.
- Six tests supplémentaires. Total : 220 tests réussis via `npm test` (Node.js >=20).

## Limites

La route de diagnostic ne remplace pas les essais sur matériel réel, la synchronisation vérifiée des horloges, les radios physiques ou les procédures de sécurité. La radio audio collective et le déploiement AWS restent à réaliser.
