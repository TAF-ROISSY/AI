#!/bin/sh
# Archive reproductible de la révision Git, sans les fichiers locaux du Mac.
set -eu
if [ "$#" -ne 1 ]; then
    printf '%s\n' 'Usage : sh jarvis/tests/package-preview.sh CHEMIN_ARCHIVE.tar' >&2
    exit 2
fi
destination=$1
root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
stage=$(mktemp)
trap 'rm -f "$stage"' EXIT
git -C "$root" archive --format=tar HEAD jarvis > "$stage"
(set -C; cat "$stage" > "$destination")
python3 - "$destination" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys

with Path(sys.argv[1]).open("rb") as stream:
    digest = sha256()
    for block in iter(lambda: stream.read(65536), b""):
        digest.update(block)
print(digest.hexdigest())
PY
