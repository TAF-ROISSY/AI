# Phase 3 — V23 : échange signé des brouillons

Le module `phase3-signed-exchange.js` permet de signer un manifeste d'observations hors ligne avec une clé HMAC-SHA256 spécifique au poste et de vérifier son intégrité, sa station et son identifiant de lot. Le consommateur doit conserver durablement les identifiants de lots déjà acceptés pour empêcher les rejouements : le module reçoit un `Set` et ne le persiste pas.

**Limites :** module cryptographique isolé, non raccordé à une API d'import ni à une gestion de secrets. Ne pas placer de clé de station dans le navigateur. La signature atteste la connaissance de la clé partagée, pas l'identité physique ni l'exactitude de l'horloge. Une compromission de la clé permet la falsification. Aucun départ ou temps officiel n'est autorisé. Les essais matériels et le déploiement restent à réaliser.
