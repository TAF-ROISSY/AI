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

## Accès propriétaire et intégration TAF OPS

JARVIS est personnel. Seule l'identité de Christophe, liée à un identifiant stable de son fournisseur d'identité, doit pouvoir ouvrir une session ou utiliser ses API sur AWS. Appliquer ce contrôle côté serveur sur chaque route avant de rendre l'instance accessible. La clé de recette locale n'est pas un contrôle d'identité de production.

Pour les tâches TAF, le serveur privé JARVIS appelle les API métier TAF OPS avec une identité autorisée et le périmètre professionnel complet attribué à Christophe. Vérifier ces habilitations avec le responsable du serveur et respecter les validations des opérations sensibles. Conserver les secrets du connecteur sur l'hôte privé. TAF OPS ne reçoit aucun accès à JARVIS et ne contient ni interface, ni route, ni lien vers le service personnel. Le module TAF OPS proposé précédemment est abandonné.

### Connecteur sortant disponible

Instancier `jarvis.server.taf_ops.TafOps` avec l'adresse HTTPS configurée côté AWS, l'émetteur et le sujet immuable de Christophe, un chargeur de jeton TAF et un journal serveur. Passer à `read` uniquement les attributs de la session propriétaire après validation de la signature, de l'émetteur, de l'audience et de l'expiration. Les attributs du corps HTTP ne font pas foi. Employer sur TAF OPS une identité autorisée. Conserver et renouveler son jeton dans le backend.

Premiers accès codés à partir des routes existantes : clients, dossiers et archives, factures, métadonnées de documents, devis, tarifs, prospects, incidents et recouvrement. Les filtres repris sont `client_id` sur les dossiers et `case_id` sur les factures, documents, devis et incidents. Le code utilise GET et refuse les destinations redirigées. Les pièces binaires, les routes non encore recensées, les données non exposées et les modifications restent à intégrer. Avant d'envoyer un résultat à un fournisseur IA, projeter les seuls champs autorisés pour cette mission.

Après démarrage sur l’hôte privé, utiliser `python3 -m jarvis.server.host_check --database CHEMIN_SQLITE --port PORT_LOCAL` pour valider la base, le volume et la réponse HTTP locale. Le JSON et le code de sortie conviennent à une exécution périodique par le superviseur de l’hôte. Choisir le seuil disque et les contrôles de dépendances selon les services activés.

Pour la surveillance continue, configurer le superviseur du serveur pour exécuter périodiquement la commande `host_check` avec `--publish`, en dehors du processus HTTP. Remonter le code de sortie et conserver le rapport JSON même si le service ou SQLite est momentanément indisponible. En recette, vérifier une première exécution saine, un défaut contrôlé, l’absence de doublon et le rétablissement avant d’activer en production.

### Installer la surveillance sur un hôte Linux avec systemd

Les unités dans `jarvis/deploy/systemd` supposent que le dépôt est sous `/opt/jarvis`, que le compte de service est `jarvis`, et que la base se trouve dans `/var/lib/jarvis/jarvis.sqlite` avec le serveur en écoute locale sur le port 8765. Adapter ces valeurs à l’hôte avant l’installation. Si JARVIS tourne dans un environnement virtuel, utiliser le même interpréteur Python dans `ExecStart`. Pour l’option `--publish`, le compte doit pouvoir écrire dans le répertoire de la base, y compris les fichiers auxiliaires SQLite. Adapter aussi `ReadWritePaths` si la base se trouve ailleurs.

Sur l’hôte de recette, après validation des chemins et du compte de service :

```sh
sudo install -m 0644 jarvis/deploy/systemd/jarvis-host-check.service jarvis/deploy/systemd/jarvis-host-check.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/jarvis-host-check.service /etc/systemd/system/jarvis-host-check.timer
sudo systemctl daemon-reload
sudo systemctl start jarvis-host-check.service
sudo journalctl -u jarvis-host-check.service -n 30 --no-pager
sudo systemctl enable --now jarvis-host-check.timer
systemctl list-timers jarvis-host-check.timer
```

Le minuteur relance le contrôle cinq minutes après chaque exécution. Le rapport du service reste dans le journal systemd si le serveur HTTP ou SQLite est indisponible. Retirer la surveillance avec `sudo systemctl disable --now jarvis-host-check.timer`.

### Démarrer la préproduction privée

L’unité `jarvis/deploy/systemd/jarvis-staging.service` attend un paquet vérifié sous `/opt/jarvis-staging` et un compte système dédié `jarvis-staging` portant le groupe du même nom. Elle crée le répertoire de données privé `/var/lib/jarvis-staging` et utilise le port de boucle locale 8766. Adapter l’interpréteur Python si des dépendances sont installées dans un environnement virtuel. Utiliser une base dédiée ou une copie de recette autorisée.

Préparer `/etc/jarvis/staging.env` avec le propriétaire root et des permissions 0600. Y renseigner uniquement `JARVIS_PREVIEW_KEY`, avec une clé privée générée pour cette recette. Installer l’unité sous `/etc/systemd/system/`, exécuter `sudo systemctl daemon-reload` puis `sudo systemctl start jarvis-staging.service`. Vérifier `curl --fail http://127.0.0.1:8766/health` et le journal avec `sudo journalctl -u jarvis-staging.service`. Pour accéder au navigateur depuis un autre appareil, utiliser un tunnel SSH autorisé vers ce port. L’activation au démarrage et le raccordement des comptes de recette se décident après ces vérifications.

La recette GitHub Linux couvre la chaîne complète avec des données fictives. Elle sauvegarde la base de l’unité systemd en fonctionnement, restaure le paquet vérifié dans un dossier distinct et démarre la copie pour vérifier son contenu par HTTP. Sur AWS, reproduire l’exercice avec une base de recette autorisée et l’archive exacte de la révision retenue pour le retour arrière.

Pour le bilan nocturne, adapter puis installer `jarvis-nightly-report.service` et `jarvis-nightly-report.timer` depuis `jarvis/deploy/systemd`. Vérifier les unités avec `systemd-analyze verify`, recharger systemd puis activer le minuteur en recette. Il publie à 7 h, heure de Paris, et rattrape le dernier créneau au redémarrage. Vérifier la première publication et la déduplication sur la base de recette.

### Démarrer une version approuvée en recette

L’unité facultative `jarvis-reviewed.service` utilise le compte `jarvis-staging` et écoute sur la boucle locale au port 8767. Préparer `/var/lib/jarvis-reviewed` en mode 0700 sous ce compte, ainsi que `/etc/jarvis/reviewed.key` en mode 0600 sous root avec une clé de recette dédiée, seule sur sa ligne. systemd remet cette clé au service avec `LoadCredential`. Préparer et sélectionner l’archive approuvée avec `jarvis.server.staging_release` avant tout démarrage. L’unité ouvre `memory.sqlite` depuis le répertoire sélectionné par `current`.

Après avoir installé l’unité, utiliser `sudo systemctl start jarvis-reviewed.service`, puis contrôler `/health` et un parcours authentifié. Pour un retour arrière, arrêter ce service de recette, sélectionner l’empreinte précédente en indiquant l’empreinte active attendue, puis redémarrer et vérifier les données. Chaque copie conserve sa propre base. Les écritures effectuées dans une version ne sont pas transférées à l’autre.
