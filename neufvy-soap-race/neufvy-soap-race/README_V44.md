# V44 — Fiabilisation de la radio collective

- Canal WebRTC : bouton **Quitter le canal**, libération explicite côté serveur et suppression immédiate des participants partis.
- Limite serveur à 9 postes simultanés (un émetteur + 8 auditeurs), plutôt qu'une limitation uniquement côté navigateur.
- Surveillance de la connexion du canal toutes les 2 secondes ; après deux échecs successifs, le navigateur ferme les flux audio et demande une reconnexion manuelle.
- Les sessions expirées sont purgées avant toute signalisation.
- La V44 ne contient pas de SFU et n'a pas été validée sur iPhone/Android réels. TURN et HTTPS sont nécessaires.
- Aucun changement AWS. Les radios physiques de sécurité restent indispensables.
