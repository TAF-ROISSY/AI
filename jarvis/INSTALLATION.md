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
