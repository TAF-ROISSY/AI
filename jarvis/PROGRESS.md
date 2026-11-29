# Point de reprise

Branche `codex/jarvis-evolution`. Après récupération, exécuter `sh jarvis/tests/check.sh`. Les nouveaux composants SQLite et le routeur sont exécutables dans les tests et distincts du serveur historique.

| Périmètre | Critères couverts |
| --- | --- |
| Mémoire | 4/4 critères du lot local vérifiés : persistance, cloisonnement logique, recherche textuelle, suppression avec provenance capturée. Ce lot ne couvre ni la recherche sémantique ni la mise en service. |
| Routage | 3/3 critères du lot simulé vérifiés : filtrage par univers, basculement, conservation du coût réservé après un résultat incertain. Aucun fournisseur réel raccordé. |
| Tous les modules | La matrice et les critères de recette sont dans [README.md](README.md). Les pourcentages de livraison globale restent à déterminer après définition d'une recette complète par module. |

Reprendre en priorité l'identification du serveur historique et le contrat d'authentification. Raccorder ensuite la sélection des routes et la persistance des données à des sessions autorisées. Voir [BLOCKERS.md](BLOCKERS.md) pour les dépendances de recette.

Les modules JAR-009 à JAR-012 ont maintenant des composants locaux. Prochaine intégration : ajouter un transport authentifié avec enrôlement et révocation de l’agent, puis raccorder le registre aux transports REST et MCP. Tester l’agent sur Windows et relier les règles d’alerte à un canal de recette. La mise en production attend la validation du propriétaire.

Pour reprendre sur AWS, consulter [CLAUDE_AWS.md](CLAUDE_AWS.md). Une recette HTTP locale du client et de la mémoire est disponible.

Le connecteur serveur TAF OPS se trouve dans `server/taf_ops.py`. Le prochain jalon est de le raccorder aux sessions AWS vérifiées et de vérifier le périmètre métier autorisé en recette. Voir [CLAUDE_AWS.md](CLAUDE_AWS.md).

Missions locales et alertes : `server/missions.py` et commandes dans la recette HTTP. Les opérations externes et la livraison push restent à intégrer. Mémoire : outil d'import documenté dans [INSTALLATION.md](INSTALLATION.md).

Un lot a été codé et committé pour chacun des quinze modules. Voir [MODULES.md](MODULES.md) pour les critères réalisés et le reste à faire. La recette complète locale est passée le 29 novembre 2026.

Deuxième passage JAR-001 à JAR-015 : voir le tableau des résultats dans [MODULES.md](MODULES.md). Les recettes réelles sur appareils et services nécessitent encore un environnement de préproduction.
