# V34 — TURN authentifié (préparation du déploiement AWS)

Cette version raccorde l’audio WebRTC individuel à des **identifiants TURN éphémères** générés côté serveur pour les comptes radio authentifiés.

## Configuration (non déployée)

- `NSR_AUTH_FILE` : activer le mode authentifié existant ; aucun accès TURN en mode démonstration.
- `NSR_TURN_URL=turns:radio.example.org:5349?transport=tcp` : remplacer par le domaine réel et un certificat valide.
- `NSR_TURN_SECRET` : secret aléatoire fort (au moins 32 caractères) ; identique à `static-auth-secret` de coturn ; **ne jamais le committer**.
- Configurer coturn avec `use-auth-secret`, `realm` et `static-auth-secret`, TLS et filtrage réseau strict.
- Le serveur doit être exposé via HTTPS avant tests sur téléphone.

## Limites

- La radio collective / SFU n'est pas encore intégrée.
- La configuration TURN est exigée pour les appels individuels ; sans TURN, l'appel échoue au lieu de revenir silencieusement à un réseau non contrôlé.
- Tests logiciels uniquement : pas de test réel multi-réseaux, iPhone, TLS, qualité audio ou montée en charge.
- Les radios physiques de sécurité restent indépendantes. Les boutons STOP restent prioritaires.
- Aucun serveur AWS n'a été créé et aucun secret AWS n'est inclus.
