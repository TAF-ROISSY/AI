# V38 — Chronométrage matériel signé et podium officiel

- POST `/api/timing/hardware` : entrée de capteurs authentifiée par signature HMAC-SHA256, avec `station` (DEPART/INTERMEDIAIRE/ARRIVEE), `runId`, `eventId`, `observedAt` (UTC ISO millisecondes) et `signature` (hex).
- Signature calculée sur `station + "\n" + runId + "\n" + eventId + "\n" + observedAt`, secret `NSR_HARDWARE_TIMING_SECRET` (32 caractères minimum). Exiger HTTPS et limiter l'accès réseau au matériel autorisé lors du déploiement.
- Idempotence par `eventId` persisté, fenêtre d'horodatage et contrôle d'état; l'intermédiaire signé alimente le panneau public. Les observations DEPART/ARRIVEE alimentent la revue humaine existante et **ne déclenchent jamais un départ ou une arrivée physique**.
- Le podium apparaît sur `/live.html` seulement après validation officielle du classement par la direction.
- Limites : adaptateur HTTP générique, pas de pilote spécifique de cellule ni synchronisation NTP/PTP vérifiée automatiquement. Tests en conditions réelles, sécurité réseau, synchronisation des trois horloges et intégration au matériel restent nécessaires. Pas prêt pour une compétition homologuée.
