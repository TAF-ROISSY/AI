# V39 — LIVE SHOW fiabilisation de l'écran spectateurs

- Grand écran `/live.html` : tableau des trois meilleurs intermédiaires, temps et classement.
- La vidéo de présentation autorisée est prioritaire sur la photo, sinon photo.
- Détection d'absence de données (> 6 s) : l'écran marque le chronomètre comme indisponible au lieu d'afficher un temps qui continue sans contrôle.
- Lors d'une suspension de course, le chronomètre public est masqué ; aucune autorisation de départ n'est modifiée.
- Fonctions pures de présentation testées, sans action sur la sécurité physique.

## Limites avant utilisation sur le terrain

Pas de pilote matériel spécifique ni d'étalonnage / synchronisation NTP/PTP prouvée ; pas de diffusion audio WebRTC collective validée sur appareils réels. Le relais TURN et les essais sur plusieurs réseaux restent nécessaires. Pas de déploiement AWS, ni d'homologation. Les résultats publics sont indicatifs jusqu'à validation humaine.
