#!/bin/sh
# Le collecteur doit provenir d’un checkout de confiance.
set -eu
if [ "$#" -ne 3 ]; then
  printf '%s\n' 'Usage : sh jarvis/tests/check-release-container.sh ARCHIVE SHA256 IMAGE_LOCALE' >&2
  exit 2
fi
root=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
mkdir -p "$scratch/driver/jarvis/server" "$scratch/driver/jarvis/tests"
for module in backup missions rollback; do
  cp "$root/jarvis/server/$module.py" "$scratch/driver/jarvis/server/"
done
cp "$root/jarvis/tests/measure_release.py" "$scratch/driver/jarvis/tests/"
cp "$1" "$scratch/candidate.tar"

docker run --rm --pull=never --network=none --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges --pids-limit=64 --memory=256m --cpus=1 \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m \
  --mount "type=bind,source=$scratch/driver,target=/driver,readonly" \
  --mount "type=bind,source=$scratch/candidate.tar,target=/candidate.tar,readonly" \
  --workdir /driver --entrypoint python "$3" -E -B -m jarvis.tests.measure_release \
  --archive /candidate.tar --sha256 "$2"
