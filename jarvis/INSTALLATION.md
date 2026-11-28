# Installation en développement

Récupérer la branche depuis GitHub. Exécuter `sh jarvis/tests/check.sh` avec Node.js et Python 3.9 ou ultérieur. Pour ouvrir l'interface depuis la racine du dépôt, lancer `python3 -m http.server 8000 --bind 127.0.0.1` puis ouvrir `http://localhost:8000/jarvis/`.

Utiliser un serveur de recette dans les réglages pour les fonctions connectées. Pour l'installation sur un appareil distinct, servir la PWA via HTTPS. Les fichiers `server/*.py` sont importables, sans processus HTTP inclus. Les intégrer au serveur autorisé et placer leurs données dans un répertoire privé, hors de la racine servie.
