#!/bin/bash
cd "$(dirname "$0")"
if ! command -v node >/dev/null 2>&1; then
  echo "Node.js 20+ requis : https://nodejs.org/"
  read -r -p "Appuyez sur Entrée pour quitter..." _
  exit 1
fi
(sleep 2; open http://127.0.0.1:4173) &
node server.js
