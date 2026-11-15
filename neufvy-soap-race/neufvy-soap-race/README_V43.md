# V43 — WebRTC audio collectif expérimental

- `public/radio.html` : rejoindre le canal, maintenir pour parler (pointer/tactile/clavier), réception audio des autres postes, nettoyage des flux, extinction micro si onglet masqué.
- Signaux SDP/ICE transmis via API authentifiée existante. Relais TURN obligatoire (`NSR_TURN_URL` et `NSR_TURN_SECRET`).
- Maillage navigateur limité à 8 auditeurs ; au-delà, prévoir SFU et serveur TURN.
- La réservation de parole expire après 12 secondes ; l'émission est arrêtée à expiration (pas de renouvellement automatique).
- Aucun test réel multi-iPhone, ni serveur TURN installé ; le navigateur peut exiger une interaction pour lire le son.
- La radio numérique est non critique et ne remplace jamais les radios physiques.
- Aucune cellule de chronométrage ni modification AWS.
