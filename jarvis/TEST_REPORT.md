# Rapport de tests

Commande exécutée : `sh jarvis/tests/check.sh`. Résultat : trois tests JavaScript et dix-neuf tests Python réussis, plus contrôles de syntaxe JavaScript.

- JavaScript : cache, interruption vocale et contrôle de la saisie en conduite, avec doubles de navigateur.
- SQLite réel : plafonds, concurrence, déduplication persistante, dépassement constaté et mémoire séparée par univers.
- Routage : adaptateurs simulés et registre SQLite réel. Basculement, filtrage et réservation après résultat incertain.

- Opérations locales : système et dossiers configurés sur Mac, refus et journalisation, droits par opération et échec du journal avant exécution.
- Maintenance et alertes : décision à partir de mesures fournies, horaires de Paris et politiques de priorité.

Les essais sur appareils, API externes, comptes professionnels et préproduction sont encore à réaliser. Aucun appel IA payant effectué.

Le test HTTP a servi le client sur la boucle locale, vérifié le contrôle d’accès, enregistré une note et relu la note après redémarrage sur la même base. Il a aussi vérifié que le code serveur ne figure pas parmi les ressources servies. Le navigateur et AWS restent à tester.

Six tests TAF OPS sur réponses simulées couvrent identité, droits, routes, filtres, décimales, refus amont et redirections. Aucun appel vers TAF OPS réel.

Rappels : planification, échéance, priorité, concurrence, annulation et accusé de lecture sur SQLite, avec vérification HTTP après redémarrage. Import mémoire : rejet atomique d'un lot invalide, provenance, déduplication et séparation des univers.
