# Installation en développement

Récupérer la branche depuis GitHub. Exécuter `sh jarvis/tests/check.sh` avec Node.js et Python 3.9 ou ultérieur. Pour ouvrir l'interface depuis la racine du dépôt, lancer `python3 -m http.server 8000 --bind 127.0.0.1` puis ouvrir `http://localhost:8000/jarvis/`.

Utiliser un serveur de recette dans les réglages pour les fonctions connectées. Pour l'installation sur un appareil distinct, servir la PWA via HTTPS. Les fichiers `server/*.py` sont importables, sans processus HTTP inclus. Les intégrer au serveur autorisé et placer leurs données dans un répertoire privé, hors de la racine servie.

## Recette locale avec mémoire

Depuis la racine du dépôt, sur Mac ou Linux :

```sh
preview_dir=$(mktemp -d)
export JARVIS_PREVIEW_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')
printf '%s\n' "$JARVIS_PREVIEW_KEY"
PYTHONDONTWRITEBYTECODE=1 python3 -m jarvis.server.preview --database "$preview_dir/memory.sqlite"
```

Ouvrir `http://127.0.0.1:8765/jarvis/`. Dans les réglages, saisir `http://127.0.0.1:8765` comme adresse du serveur et utiliser la clé de recette créée par la commande. Le diagnostic signale l'absence de Claude. Fermer les réglages après avoir enregistré. Essayer `/noter Rendez-vous jeudi` puis `/chercher jeudi` avec la saisie texte. Pour vérifier la persistance, redémarrer le module avec la même base et la même clé.

### Rappels et fil local

Dans le dialogue de recette, saisir `/rappel 5 Appeler le cabinet`, puis `/missions`. À l'échéance, le rappel devient visible dans `/alertes`. Le serveur local traite les rappels toutes les deux secondes lorsqu'il est lancé. Au redémarrage sur la même base, il reprend les rappels arrivés à échéance. Utiliser `/alerte-lue ID` ou `/annuler-rappel ID` avec la référence affichée.

### Import de mémoire

Importer du Markdown ou du texte UTF-8 en précisant une provenance. Le format JSON est une liste d'objets `{"text":"…","source":"…"}`. Les mêmes textes et sources sont dédupliqués dans l'univers choisi.

```sh
python3 -m jarvis.server.import_memory --database /chemin/prive/memory.sqlite --realm personal --source "Export Claude" notes.md
```

Pour un rappel périodique, utiliser `/rappel-recurrent 60 Vérifier les dossiers`. Après interruption, un rappel échu est publié et le prochain créneau reste aligné sur la planification initiale.

Pour exporter les notes d'un seul univers vers un nouveau fichier, utiliser `python3 -m jarvis.server.export_memory --database /chemin/prive/memory.sqlite --realm personal notes.json`. Les exports volumineux peuvent dépasser les limites d'un import unique. Fractionner alors le fichier en lots.

### Sauvegarde et restauration locales

Créer une copie complète vérifiée dans un répertoire privé : `python3 -m jarvis.server.backup /chemin/prive/memory.sqlite /chemin/prive/backup.sqlite`. Pour restaurer, recopier la sauvegarde vers un nouveau chemin, puis tester le démarrage sur cette nouvelle base. Protéger les fichiers par les permissions du dossier et le chiffrement du volume. L'historique de recette contient des échanges, et la sauvegarde conserve aussi cet historique.

### Préparation d'un paquet de recette

Depuis la révision Git retenue, utiliser `sh jarvis/tests/package-preview.sh /chemin/vers/jarvis-recette.tar`. La commande archive uniquement les fichiers versionnés sous `jarvis/` et affiche l'empreinte SHA-256. Conserver l'archive précédente pour un retour arrière. Rattacher la base de recette privée à part, après vérification de sa sauvegarde. Le paquet est destiné à une utilisation locale et ne configure aucun service AWS.

Pour reprendre un fil en recette, ouvrir le centre de commande puis **Reprendre un fil récent**. Pour corriger une note, effectuer `/notes MOT` puis `/corriger-note ID NOUVEAU TEXTE`. Le rapport nocturne est disponible sous `/alertes-nuit`.

Le dialogue local accepte `/proposer-rappel 5 Appeler le cabinet`. La carte de validation doit être confirmée avant l'enregistrement. `/comparer openai anthropic TEXTE` compare des routes configurées par l'intégrateur. Le démarrage standard ne configure aucun fournisseur. Le connecteur iCloud en lecture requiert un compte autorisé et un mot de passe d'application conservé côté serveur.

### Exercice de retour arrière

Depuis le dépôt courant, préparer une recette indépendante avec le paquet précédent, son empreinte et la sauvegarde compatible :

```sh
python3 -m jarvis.server.rollback /chemin/jarvis-precedent.tar EMPREINTE_SHA256 /chemin/sauvegarde.sqlite /chemin/nouvelle-recette
```

Le dossier de destination doit être nouveau. Ouvrir ce dossier et exécuter `sh jarvis/tests/check.sh`. Pour lancer cette révision, suivre les instructions de recette ci-dessus avec le fichier `memory.sqlite` préparé dans ce dossier. La commande ne bascule aucun service actif. Comparer les données et les comportements avant toute décision de bascule sur l'hôte privé.

Dans la recette actuelle, **Commandes → Alertes** ouvre les rappels non lus. **Marquer comme lue** retire l'alerte du fil partagé. La commande `/alertes` reste disponible.

### Diagnostic d’un appareil en recette

Le propriétaire peut enrôler un appareil avec `POST /api/v1/devices/enroll`, corps JSON `{"label":"Mac de recette"}` et en-tête `X-Jarvis-Key`. Conserver le jeton renvoyé dans un emplacement privé. L’agent le lit depuis `JARVIS_DEVICE_TOKEN` à l’exécution de `python3 -m jarvis.server.agent_cli report --port 8765`. Le rapport contient le système et l’architecture. Il est consultable via **Commandes → Budget et sécurité → Appareils autorisés**.

`POST /api/v1/devices/stop`, réservé au propriétaire, révoque tous les jetons d’appareil. `POST /api/v1/devices/resume` permet de nouveaux enrôlements. Ces routes sont limitées au serveur de boucle locale. Le transport distant, ses règles TLS et l’authentification propriétaire de production ne sont pas activés.

Dans **Commandes → Alertes**, activer les notifications d’alertes urgentes et accorder la permission du navigateur. En recette locale, `/rappel-urgent 0 Vérifier le dossier` crée un rappel de priorité urgente. Les notifications sont vérifiées toutes les 30 secondes pendant que la page tourne, hors mode conduite et hors de la plage 23 h–7 h à Paris. Le navigateur ou l’appareil peut suspendre ce contrôle. Le système affiche un message générique sans le contenu du rappel. [Fonctionnement des notifications navigateur](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerRegistration/showNotification)

Avec Chrome et Node.js 22 ou ultérieur, exécuter `node jarvis/tests/check-browser.cjs` pour la recette navigateur locale. Pour un chemin Chrome personnalisé, renseigner `JARVIS_CHROME`. Le test utilise un profil temporaire et des rappels fictifs.

L’option **Interrompre la réponse en parlant** utilise le microphone pendant la synthèse dans une conversation mains libres. Elle est désactivée par défaut. Le tampon local est écarté si la lecture se termine sans interruption. Après détection, le chemin de transcription existant prend le relais. Tester d’abord à l’arrêt avec un casque.

Pour le diagnostic distant, l’agent accepte `report --server https://hote-prive.example`. L’intégrateur doit exposer et sécuriser la route `/api/v1/devices/report` sur l’hôte privé. Le serveur de recette local reste lié à la boucle locale.

Le Web Push est facultatif et désactivé au démarrage standard. En Python 3.10 ou ultérieur, installer les dépendances de `jarvis/requirements-push.txt` dans l'environnement privé. Fournir `JARVIS_PUSH_PUBLIC_KEY`, `JARVIS_PUSH_PRIVATE_KEY`, `JARVIS_PUSH_CONTACT` (adresse mailto) et `JARVIS_PUSH_HOSTS` (noms d'hôtes exacts séparés par des virgules) depuis la configuration privée. La clé privée reste côté serveur. Le processus de recette examine les alertes non lues toutes les 15 secondes quand le transport est configuré. Les alertes urgentes sont envoyées silencieusement sous forme d'un signal générique hors heures de nuit. En cas de résultat incertain, l'envoi n'est pas rejoué automatiquement. Aucun compte de livraison réel n’est renseigné dans le dépôt.

### Intégrations facultatives

Pour la recette IA, configurer côté serveur `JARVIS_ENABLE_PAID_TESTS=1` et `JARVIS_AI_ROUTES` comme un tableau JSON comportant `provider`, `model`, `reserve_cents`, `input_eur_per_million`, `output_eur_per_million` et éventuellement `max_output`. Les plus petits coûts sont arrondis au centime supérieur. Définir des tarifs EUR et des réservations justifiés avant d'autoriser un appel. Les clés des fournisseurs sont attendues dans les variables serveur correspondantes. Les routes de recette sont réservées à l’espace personnel et soumises au plafond de test existant. `/collaborer openai anthropic TEXTE` transmet la demande et le premier brouillon au second fournisseur pour relecture.

Pour `/briefing`, le serveur lit, lorsqu'ils sont définis, `JARVIS_GRAPH_ACCESS_TOKEN` avec `JARVIS_GRAPH_TASK_LIST` et/ou `JARVIS_ICLOUD_USERNAME` avec `JARVIS_ICLOUD_APP_PASSWORD`. Le jeton Graph est fourni par l’intégrateur et peut expirer. Les deux comptes sont facultatifs. Le briefing, enregistré dans l’historique de recette, ne quitte pas le serveur pour un modèle externe. `/brouillon TEXTE` prépare un texte local à relire.

Pour tester la demande de diagnostic, utiliser **Appareils autorisés → Demander un diagnostic**, puis lancer l’agent enrôlé avec `python3 -m jarvis.server.agent_cli work-once --port 8765`. Cliquer **Vérifier le diagnostic** pour lire le résultat. Les demandes expirent après cinq minutes. Le protocole d’agent n’accepte que le diagnostic système.

La clé propriétaire locale permet d’obtenir une session de 15 minutes par `POST /api/v1/auth/session`. Le jeton retourne dans le corps de la réponse une seule fois et s’utilise avec `Authorization: Bearer …`. `POST /api/v1/auth/session/revoke` le révoque. Cette couche reste dédiée à la recette locale.

Pour comparer un lot de recette à une référence, utiliser `python3 -m jarvis.server.review_release reference.json candidat.json paquet.tar --allow-file jarvis/index.html`. Les rapports exigent `tests_passed`, `security_passed` et un objet `scenarios` associant chaque identifiant à `latency_ms` et `cost_cents`. Le rapport candidat contient aussi `artifact_sha256` et `changed_files`. Utiliser des rapports issus d’une recette contrôlée. La commande statue uniquement sur la préparation d’une revue.

### Calendrier iCloud et suivis

Pour activer le calendrier iCloud, installer les dépendances facultatives de `jarvis/requirements-calendar.txt` avec Python 3.10 ou ultérieur. Définir côté serveur l'URL HTTPS de la collection avec `JARVIS_ICLOUD_CALDAV_URL`, en plus des identifiants iCloud dédiés. Le connecteur accepte les collections sur `caldav.icloud.com` et ses points de service CalDAV régionaux configurés. Il demande au serveur de développer les événements récurrents et compte comme omise une récurrence renvoyée sous une forme brute. `/briefing` inclut désormais cette source.

- `/fils-outlook` affiche les références des fils récents.
- `/suivre-reponse ID_OUTLOOK MINUTES OBJET` démarre le suivi d’un fil choisi à partir de maintenant.
- `/reponses` vérifie la présence d’un nouveau message et ajoute une alerte locale si l'échéance est atteinte.
- `/rappels-agenda` crée des rappels locaux pour les rendez-vous des trente prochaines minutes.
- `JARVIS_EXECUTIVE_BACKGROUND=1` exécute les deux contrôles toutes les cinq minutes lorsque le serveur de recette tourne avec les comptes configurés. Les rappels n'envoient aucun mail.

### Recherche par sens et arbitrage des faits

Installer et configurer séparément un moteur Ollama local. Désactiver ses fonctions cloud avec `OLLAMA_NO_CLOUD=1` côté Ollama, puis démarrer le service sur sa boucle locale. Renseigner `JARVIS_LOCAL_EMBEDDING_MODEL` avec le nom d'un modèle local chargé, `JARVIS_LOCAL_EMBEDDING_OFFLINE=1` pour confirmer cette configuration et, si nécessaire, `JARVIS_LOCAL_EMBEDDING_PORT`. La recette standard n'active aucun moteur. La recherche inspecte au maximum les 64 notes personnelles les plus récentes. Le réglage JARVIS ne peut pas forcer un service Ollama indépendant à désactiver son cloud. [Options officielles Ollama](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features)

- `/chercher-sens TEXTE` cherche des notes proches du sens du texte.
- `/fait cle valeur` enregistre un fait explicite. Une valeur différente pour la même clé attend une décision.
- `/contradictions` montre les valeurs actuelles et proposées. Utiliser `/adopter-fait ID` ou `/refuser-fait ID`.

Dans **Commandes → Alertes**, l’option d’annonce vocale requiert une voix française locale installée sur l’appareil. Elle est désactivée par défaut. JARVIS annonce uniquement la présence d’une alerte urgente, en mode vocal au premier plan et lorsque le dialogue est au repos.

Pour limiter un fournisseur, configurer côté serveur `JARVIS_PROVIDER_MONTHLY_LIMITS` avec un objet JSON tel que `{"openai":500,"anthropic":300}`. Les montants sont en centimes et ces plafonds s'ajoutent aux plafonds globaux de 20 € par mois et 2 € pour les tests. La configuration est persistée dans le registre. Une variable absente conserve la configuration enregistrée, et un objet vide retire les plafonds individuels. Le centre de commande présente les montants confirmés et réservés par modèle, par espace et par type d'usage.

Pour rattacher un appel IA à une mission existante dans le dialogue de recette, relever sa référence dans `/missions`, puis saisir `/mission RÉFÉRENCE /ia auto QUESTION`. Le préfixe fonctionne aussi avec `/comparer` et `/collaborer`. Chaque tentative conserve la même référence, y compris les replis et la relecture. Le centre de commande affiche les 25 missions du mois aux montants les plus élevés, en distinguant charges et réservations. Les appels sans référence restent inclus dans le total général.

Le fil privé et la commande `/alertes` vérifient les budgets. Avec Web Push configuré, la vérification s’effectue également avant les envois en arrière-plan. Chaque vérification signale le plus haut seuil observé parmi 50 %, 75 %, 90 % et 100 %, charges et réservations cumulées. Un seuil donné est publié une fois par mois pour le budget global et les plafonds fournisseurs, et une seule fois pour le budget des essais. Le signal Web Push garde son contenu générique.

Le détail par connecteur IA distingue OpenAI Responses, Anthropic Messages et Gemini GenerateContent. Une tentative dont le coût reste incertain est affichée comme réservée sur le connecteur utilisé, même si une autre tentative répond. Les entrées historiques sans identifiant de connecteur restent visibles sous « Connecteur non renseigné ».

### Rapprocher un relevé fournisseur avec le registre IA

Préparer un fichier JSON local à partir des relevés des comptes utilisés par JARVIS uniquement. Normaliser les montants en centimes EUR, sur le même mois de facturation que le registre (Europe/Paris), en utilisant un périmètre comparable et des montants hors taxes. Indiquer explicitement zéro pour un fournisseur dont le relevé couvre le mois sans dépense.

```json
{"month": "2026-11", "currency": "EUR", "providers": {"openai": 125, "anthropic": 0, "gemini": 32}}
```

```sh
python3 -m jarvis.server.reconcile_budget --database /chemin/prive/jarvis.sqlite --statement /chemin/prive/releve.json
```

La commande lit la base sans la modifier. Le rapport distingue l’écart entre relevé et registre, les réservations non résolues, les montants historiques sans attribution et les fournisseurs sans relevé. Codes de sortie 0 pour un rapprochement sans écart ni réserve, 1 pour un écart ou un relevé incomplet, 2 pour une erreur d’entrée ou de lecture. Les totaux concordants ne prouvent pas la correspondance de chaque appel. Des écarts peuvent subsister, notamment à cause de l’arrondi par appel dans JARVIS.

### Vérifier l’hôte JARVIS

```sh
python3 -m jarvis.server.host_check --database /chemin/prive/jarvis.sqlite --port 8765
```

Le diagnostic vérifie en lecture seule l’intégrité SQLite et la présence des tables de budget et de missions. Il mesure l’espace libre sur le volume de la base (minimum configurable, 128 Mio par défaut) et, si un port est fourni, interroge `/health` sur la boucle locale. Ajouter `--require-push` ou `--require-calendar` pour contrôler la présence des modules Python facultatifs. Le rapport JSON sort avec le code 0 si tous les contrôles demandés réussissent, 1 si un contrôle échoue, et 2 si les arguments sont invalides. Ces vérifications couvrent la santé locale. Elles ne mesurent pas la disponibilité des comptes distants, la fraîcheur des sauvegardes ni la livraison des notifications.

Pour la surveillance périodique, lancer la même commande avec `--publish` depuis un superviseur sur l’hôte, sous le compte de service JARVIS. Une fréquence de cinq minutes est un point de départ. Le rapport reste disponible à chaque exécution. Le fil privé reçoit une alerte quand la liste des contrôles en échec change, puis une alerte de rétablissement. Les exécutions répétées à état identique ne créent pas de doublon. Si SQLite est indisponible, le superviseur doit relever le rapport et le code d’échec, puisque le fil privé est stocké dans cette base.

Pour rejouer automatiquement l’exercice sur la révision Git courante, lancer `python3 -B -m jarvis.tests.check_restored` après commit. L’exercice construit l’archive de `HEAD`, sauvegarde une base fictive pendant que le serveur répond, démarre un serveur depuis l’archive restaurée et vérifie l’isolement de la source, de la sauvegarde et de la copie. Le workflow GitHub Linux exécute la même commande. Utiliser l’exercice manuel ci-dessus pour une archive AWS précédente et une sauvegarde compatible.

### Sauvegarde chiffrée de la mémoire

Installer `jarvis/requirements-backup.txt` dans l’environnement Python de recette. Fournir un fichier privé contenant exactement 32 octets aléatoires, géré séparément de la sauvegarde. Les chemins de sortie doivent être nouveaux.

```sh
python3 -m jarvis.server.encrypted_backup create memory.sqlite memory.enc --key-file /chemin/prive/cle.bin
python3 -m jarvis.server.encrypted_backup restore memory.enc restored.sqlite --key-file /chemin/prive/cle.bin
```

Le chiffrement AES-256-GCM authentifie la copie. La restauration publie la base après authentification et contrôle SQLite. Les instantanés transitoires en clair sont traités dans un dossier privé sur le volume de destination. Pour la mémoire réelle, utiliser un volume chiffré et tester la restauration de la clé de secours hors du dépôt.

### Récupérer une action après un arrêt brutal

Si une action reste `running`, vérifier que le processus qui l’exécutait est arrêté. Depuis le compte de service JARVIS, marquer cette action comme incertaine par sa référence :

```sh
python3 -m jarvis.server.recover_approval --database /chemin/prive/jarvis.sqlite --action REFERENCE --executor-stopped
```

La commande ne relance aucune opération et ne traite que l’état `running`. Chercher ensuite le résultat côté connecteur. Le propriétaire peut consigner la vérification avec `POST /api/v1/actions/REFERENCE/reconcile`, en transmettant `happened` (booléen) et `evidence` (référence vérifiable).

Pour autoriser en recette la création de tâches dans la liste Microsoft To Do configurée, définir `JARVIS_GRAPH_TODO_WRITE=1` avec un jeton Microsoft délégué disposant de `Tasks.ReadWrite`. Utiliser une liste de recette autorisée. `/proposer-tache TITRE` prépare la demande pour cinq minutes. La création part uniquement après validation dans JARVIS. En cas de résultat incertain, vérifier la liste et rapprocher l’action avant d’en proposer une nouvelle. [Contrat Microsoft Graph](https://learn.microsoft.com/en-us/graph/api/todotasklist-post-tasks?view=graph-rest-1.0)

Dans le centre de commande, ouvrir **Actions à suivre** pour retrouver les actions non résolues. Pour une action au résultat incertain, vérifier d’abord le résultat côté connecteur, choisir le résultat constaté, puis saisir une référence de vérification. La consignation ne relance pas l’opération.

Pour reprendre une approbation en attente depuis un autre appareil, ouvrir **Actions à suivre → Examiner la demande**. La carte affiche le détail et l’expiration de la demande existante, puis propose de la valider ou de la refuser. Le serveur vérifie l’état et l’expiration au moment de la décision.

Le propriétaire peut suspendre le connecteur de lecture des missions avec `POST /api/v1/connectors/policy`, corps JSON `{"operation":"missions.list","enabled":false}`. La règle SQLite s’applique aux nouvelles lectures du connecteur REST et à l’outil MCP local, même si le processus MCP est déjà démarré. Remettre `enabled` à `true` réactive le connecteur. Un processus lancé avec `--disable-missions` conserve sa restriction locale. Les missions restent consultables dans le centre de commande du propriétaire.

Dans **Centre de commande → Connecteurs**, la commande affiche l’état de la lecture des missions pour REST et MCP. Elle permet de suspendre ou de réactiver le connecteur sans redémarrage. Cette commande règle les accès par connecteur et laisse les missions accessibles dans le centre de commande du propriétaire.

Pour un client REST qui lit seulement les missions par connecteur, le propriétaire peut créer un jeton temporaire avec `POST /api/v1/auth/connector-session` et sa clé propriétaire. Le client reçoit uniquement le jeton et le présente comme `Authorization: Bearer …`. Pendant quinze minutes, il peut consulter `GET /api/v1/connectors` et appeler `POST /api/v1/connectors/missions.list`, sous réserve que la lecture soit activée. Présenter ce jeton à `POST /api/v1/auth/session/revoke` le révoque immédiatement. Les jetons limités utilisent une table distincte des sessions propriétaire pour conserver l’isolation lors d’un retour à une ancienne version.

La création d’un jeton fournit aussi une référence distincte du secret. Le propriétaire peut lister les références actives via `GET /api/v1/auth/connector-sessions` et retirer un accès via `POST /api/v1/auth/connector-sessions/revoke`, corps JSON `{"reference":"…"}`. La réponse de liste ne contient aucun jeton. Garder la référence de création associée au client qui a reçu le jeton.

### Collecter les mesures de recette JAR-012

Depuis une révision Git de confiance, fournir l’empreinte complète de la référence et un nouveau chemin d’archive. La commande démarre le code de l’archive dans un dossier temporaire avec une base fictive et vérifie la santé HTTP, l’accès propriétaire au budget et le refus sans clé.

```sh
python3 -B -m jarvis.tests.measure_release --reference EMPREINTE_GIT --archive /chemin/prive/jarvis.tar > /chemin/prive/mesures.json
```

Le JSON est compatible avec `jarvis.server.review_release`. Pour comparer deux révisions, utiliser le même lot de scénarios et le même hôte. Ces mesures concernent trois parcours locaux et leur coût est nul. Le dossier temporaire isole la base de recette. Pour un candidat non approuvé, exécuter la revue dans l’environnement isolé prévu et sans secrets.

Exécuter le collecteur depuis un checkout de confiance. Il lance le serveur de l’archive dans un processus distinct, avec un dossier utilisateur temporaire et une clé fictive. Le collecteur calcule les résultats à partir des réponses HTTP de boucle locale. Ces précautions écartent les secrets hérités par variables d’environnement et ne constituent pas une isolation système. Réserver les candidats non approuvés à un environnement jetable sans secrets ni accès réseau extérieur.

### Sélectionner une version en recette

Sur un hôte POSIX, utiliser un répertoire privé dédié, mode 0700, appartenant au compte qui prépare les versions. Utiliser uniquement des rapports produits par le collecteur de confiance et consigner l’approbation du propriétaire pour l’empreinte retenue.

```sh
python3 -m jarvis.server.staging_release --root /chemin/prive/recette prepare \
  --archive candidat.tar --backup sauvegarde-recette.sqlite --baseline reference.json \
  --candidate candidat.json --allow-file jarvis/index.html --approved-sha256 EMPREINTE
python3 -m jarvis.server.staging_release --root /chemin/prive/recette select \
  --approved-sha256 EMPREINTE --expected-current none
```

Pour changer de version ou revenir à une version préparée antérieure, remplacer `none` par l’empreinte actuellement sélectionnée. L’outil met à jour le lien `current` et garde chaque base de recette dans son propre répertoire. Il ne redémarre aucun processus. Pour exercer la sélection, démarrer séparément le serveur local depuis `current` avec sa propre base `memory.sqlite`.
