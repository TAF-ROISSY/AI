#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
node --check jarvis/sw.js
script_file=$(mktemp)
trap 'rm -f "$script_file"' EXIT
python3 -c 'from pathlib import Path; print(Path("jarvis/index.html").read_text().split("<script>")[1].split("</script>")[0])' > "$script_file"
node --check < "$script_file"
node --test jarvis/tests/regressions.test.cjs
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s jarvis/tests
