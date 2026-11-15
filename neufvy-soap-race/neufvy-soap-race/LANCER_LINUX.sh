#!/bin/sh
cd "$(dirname "$0")"
command -v node >/dev/null || { echo "Node.js 20+ requis"; exit 1; }
node server.js
