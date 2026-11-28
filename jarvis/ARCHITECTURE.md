# Architecture

La PWA conserve son API historique. Le serveur déjà configuré par les utilisateurs reste indépendant de ce dépôt. Les composants Python sous `server/` sont des bibliothèques prêtes à intégrer sur l'hôte privé.

| Composant | Entrée et responsabilité |
| --- | --- |
| `memory.Memory` | Stockage SQLite, recherche textuelle par univers, provenance et suppression |
| `routing.complete` | Routage ordonné par fournisseur et univers, modèle configuré et basculement sur indisponibilité |
| `budget.Budget` | Réservation atomique et persistante, déduplication et rapprochement des frais |

Le registre `connectors.Connectors` reçoit une identité et des permissions déjà vérifiées par le serveur. Son journal doit être persistant en service. `local_agent.LocalAgent` expose les informations du système et les noms des entrées dans des dossiers configurés sur la machine. Utiliser des dossiers dont le chemin ne peut pas être modifié par un tiers. Le registre et l'agent ne fournissent aucun transport réseau. Si une erreur arrive après le début de l'opération, le client doit vérifier son résultat avant de réessayer.

`maintenance.review` prépare une décision de revue à partir de résultats fournis. `notifications.channels` choisit les canaux. Les processus de mesure, de déploiement et de livraison sont des intégrations séparées.

La future session authentifiée détermine l'univers. Le serveur sélectionne les routes compatibles et garde les identifiants fournisseurs dans son coffre. Les adaptateurs transmettent le minimum de données nécessaire. Les résultats des modèles peuvent proposer des actions. Leur exécution passe par une autorisation indépendante.
