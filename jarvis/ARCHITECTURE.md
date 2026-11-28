# Architecture

La PWA conserve son API historique. Le serveur déjà configuré par les utilisateurs reste indépendant de ce dépôt. Les composants Python sous `server/` sont des bibliothèques prêtes à intégrer sur l'hôte privé.

| Composant | Entrée et responsabilité |
| --- | --- |
| `memory.Memory` | Stockage SQLite, recherche textuelle par univers, provenance et suppression |
| `routing.complete` | Routage ordonné par fournisseur et univers, modèle configuré et basculement sur indisponibilité |
| `budget.Budget` | Réservation atomique et persistante, déduplication et rapprochement des frais |

La future session authentifiée détermine l'univers. Le serveur sélectionne les routes compatibles et garde les identifiants fournisseurs dans son coffre. Les adaptateurs transmettent le minimum de données nécessaire. Les résultats des modèles peuvent proposer des actions. Leur exécution passe par une autorisation indépendante.
