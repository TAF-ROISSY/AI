# V26 — Checkpoints et verrouillage des départs

- Checkpoints de sécurité illimités, nommés librement (ex. Saut de la mairie).
- Chaque nouveau checkpoint commence au **ROUGE**.
- Bouton rouge (API) : arrêt immédiat de la piste et motif obligatoire.
- Bouton vert (API) : confirmation du secteur, **sans réouverture automatique**.
- Tous les checkpoints doivent être verts pour autoriser un départ; le mode sécurisé exige au moins un checkpoint configuré.
- Routes : `GET /api/checkpoints`, `POST /api/checkpoints/configure`, `POST /api/checkpoints/status`.
- Les postes départ / intermédiaire / arrivée et leurs temps réels nécessitent encore une conception et une intégration matérielle.
- **Pas de sécurité physique assurée par cette démonstration** : un arrêt radio indépendant et la surveillance humaine restent nécessaires.
