# V24 — intégration Phase 3 (prototype)

- Endpoint authentifié `POST /api/phase3/offline/signed-intake` : `{ "entries": [...], "envelope": {...} }`.
- Variables serveur `NSR_DEPART_HMAC_KEY` et `NSR_ARRIVEE_HMAC_KEY`, distinctes, 32 octets UTF-8 minimum. Ne jamais placer les clés dans le code client ou le dépôt.
- HMAC-SHA256 validé avant import ; anti-rejeu journalisé dans la base JSON locale et persistant au redémarrage **sur une instance unique**.
- En mode authentifié, l'ancien endpoint non signé est bloqué. En mode démonstration, il reste accessible pour les tests locaux.
- Les observations restent des brouillons non officiels et ne déclenchent jamais un départ.

## Limites avant usage réel

La base JSON locale et le serveur HTTP sur loopback ne constituent pas une infrastructure de production. Le journal anti-rejeu n'est pas transactionnel ni partagé entre instances. Les clés ne sont pas provisionnées ni renouvelées automatiquement. Il manque la validation sur deux appareils de chronométrage physiques, l'étalonnage/synchronisation, la sécurité terrain, la recette, les parcours complets des 18 modules et le déploiement AWS. Ne pas utiliser pour une course réelle.
