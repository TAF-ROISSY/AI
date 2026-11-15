# Neufvy Soap Race V27 — RADIO COURSE (socle sécurisé)

- Backend authentifié pour la signalisation START / STOP / SOS, journal d’audit, ciblage PC → tous / PC / secteur.
- Bénévole : canal général seulement, **un seul secteur visible**, affectation serveur par username.
- PC départ, arrivée, direction et sécurité : tous les secteurs, identification des postes et coordonnées fixes configurables.
- Interface `/radio.html` : état, postes, signaux et liste des secteurs.
- Configuration POST `/api/radio/post` (direction/sécurité), consultation GET `/api/radio/state`, émission POST `/api/radio/signal`.
- **Ne transmet PAS encore de son** : WebRTC/SFU, micro, gestion des sessions, carte géographique et tests terrain restent à développer. Ne pas confondre signalisation et talkie-walkie opérationnel.
- **Mode authentifié obligatoire** pour toutes les routes radio. Démonstration locale uniquement ; aucune exposition publique.
- Radio physique indépendante obligatoire ; le bouton SOS radio ne modifie pas l'état piste : utiliser STOP checkpoint.
- Ne pas utiliser en situation réelle avant revue de sécurité, tests de charge et validation terrain.
