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
