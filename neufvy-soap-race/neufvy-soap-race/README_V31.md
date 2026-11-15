# V31 — Arbitrage du canal général

Ajout d’un verrou de parole de 12 secondes renouvelable (POST `/api/radio/floor/claim`), lecture (GET `/api/radio/floor`) et libération (POST `/api/radio/floor/release`). Accessible uniquement en mode authentifié, avec périmètre de secteur vérifié. Une seule personne peut réserver le canal général à la fois.

**Limite : ce verrou ne transporte aucun audio collectif.** Les appels WebRTC restent individuels et expérimentaux. Le verrou est en mémoire : le redémarrage le libère et la présence réseau doit être validée avant usage. La radio physique reste indispensable.
