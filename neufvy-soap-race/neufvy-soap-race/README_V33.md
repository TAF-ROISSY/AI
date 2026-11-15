# V33 — Visualisation en direct du locuteur radio

- PC COURSE (départ, arrivée), direction et sécurité : identité et secteur du détenteur du canal général, affichage sur la carte schématique.
- Bénévole : état occupé/libre du canal et détails uniquement si c'est son propre secteur ; aucune identité ni secteur d'un autre bénévole divulgué via l'API du canal.
- Expiration de réservation à 12 secondes ; pas de diffusion audio collective dans cette version.
- L'interface n'affiche que les postes radio configurés et leurs coordonnées fixes.
- Les appels WebRTC individuels restent expérimentaux, et la sécurité de piste n'utilise pas la radio.
- Aucun système d'horloge/chronométrage matériel ni AWS déployé.

Tests locaux : 167/167 (`npm test`).
