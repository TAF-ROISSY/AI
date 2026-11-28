# Reprise JARVIS par Claude sur AWS

Dépôt `TAF-ROISSY/AI`, branche `codex/jarvis-evolution`, dossier `jarvis/`. Conserver le client et l'API historique. Le serveur sous `server/preview.py` est destiné à la recette locale. Son démarrage est limité à l'adresse de boucle locale.

## Vérification locale

1. Lancer `sh jarvis/tests/check.sh`. Les tests HTTP ont besoin d'une adresse de boucle locale.
2. Suivre [INSTALLATION.md](INSTALLATION.md) et vérifier la page, les réglages et le dialogue.
3. Envoyer `/noter Rendez-vous jeudi`, puis `/chercher jeudi`. Redémarrer le serveur et répéter la recherche. Ces commandes utilisent réellement SQLite. Aucun fournisseur IA ni service externe n'intervient.

## Raccordement au serveur AWS existant

1. Retrouver le code source et le mode de déploiement de l'API existante. Identifier le compte, la région, la révision déployée, les rôles IAM et les sauvegardes dans les configurations autorisées. Définir une cible de recette isolée.
2. Comparer le contrat HTTP de l'API historique avec le client et la recette locale. Vérifier `/health`, `/api/v1/actions`, `/api/v1/claude/check` et `/api/v1/chat`. Avant de changer une route, recenser ses consommateurs et couvrir leur comportement existant.
3. Utiliser le contrat d'authentification du serveur AWS. Déduire l'univers personnel ou professionnel de l'identité vérifiée. Raccorder mémoire et budget à un stockage durable. SQLite convient à un hôte privé avec un volume durable et des processus qui partagent ce fichier. Si le serveur utilise des environnements éphémères ou plusieurs hôtes indépendants, adapter la persistance à un stockage partagé et transactionnel avant d'activer le budget.
4. Ajouter les adaptateurs IA derrière le routeur et configurer côté serveur les modèles autorisés, leurs coûts maximaux et les secrets. Tester avec des adaptateurs simulés, puis dans le budget approuvé. Vérifier que les routes d'administration et de diagnostic ne peuvent pas contourner la réserve.
5. Tester la voix, les connecteurs externes et la révocation des accès en recette. Consigner appareil, révision, compte de recette et résultat. Préparer le retour arrière vers la révision AWS précédente. Attendre l'accord du propriétaire avant la production.

Poursuivre à partir de [PROGRESS.md](PROGRESS.md), [ARCHITECTURE.md](ARCHITECTURE.md) et [TEST_REPORT.md](TEST_REPORT.md).
