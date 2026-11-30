#!/bin/sh
# À exécuter uniquement sur le runner Linux éphémère de la recette.
set -eu
[ "${GITHUB_ACTIONS:-}" = true ]
sudo useradd --system --user-group --shell /usr/sbin/nologin jarvis-staging
sudo install -d -m 0755 /opt/jarvis-staging
sudo cp -R jarvis /opt/jarvis-staging/
sudo install -d -m 0700 /etc/jarvis
sudo install -m 0600 /dev/null /etc/jarvis/staging.env
printf '%s\n' 'JARVIS_PREVIEW_KEY=staging-fixture' | sudo tee /etc/jarvis/staging.env >/dev/null
sudo install -m 0644 jarvis/deploy/systemd/jarvis-staging.service /etc/systemd/system/
sudo systemctl daemon-reload
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"; sudo journalctl -u jarvis-staging.service -n 25 --no-pager; sudo systemctl stop jarvis-staging.service jarvis-reviewed.service' EXIT
sudo systemctl start jarvis-staging.service
base=http://127.0.0.1:8766
curl -fsS --noproxy '*' --retry 8 --retry-connrefused --retry-delay 1 --max-time 2 "$base/health"
test "$(curl -sS --noproxy '*' --max-time 2 -o /dev/null -w '%{http_code}' "$base/api/v1/budget")" = 401
curl -fsS --noproxy '*' --max-time 2 -H 'X-Jarvis-Key: staging-fixture' "$base/api/v1/budget" |
  python3 -c 'import json, sys; sys.exit(json.load(sys.stdin)["monthly_remaining_cents"] != 2000)'
sudo test -f /var/lib/jarvis-staging/jarvis.sqlite

chat_key=staging-fixture
chat() {
  curl -fsS --noproxy '*' --max-time 3 -H "X-Jarvis-Key: $chat_key" \
    -H 'Content-Type: application/json' --data "$1" "$base/api/v1/chat"
}

chat '{"message":"/noter notefixtureavant"}' |
  python3 -c 'import json, sys; sys.exit(json.load(sys.stdin)["reply"] != "Note enregistrée.")'
(cd /opt/jarvis-staging && sudo -u jarvis-staging /usr/bin/python3 -B -m jarvis.server.backup \
  /var/lib/jarvis-staging/jarvis.sqlite /var/lib/jarvis-staging/drill.sqlite)
sudo install -m 0600 -o "$(id -un)" /var/lib/jarvis-staging/drill.sqlite "$scratch/backup.sqlite"
chat '{"message":"/noter notefixtureapres"}' |
  python3 -c 'import json, sys; sys.exit(json.load(sys.stdin)["reply"] != "Note enregistrée.")'

digest=$(sh jarvis/tests/package-preview.sh "$scratch/jarvis.tar")
before=$(sha256sum "$scratch/backup.sqlite")
python3 -B -m jarvis.server.rollback "$scratch/jarvis.tar" "$digest" "$scratch/backup.sqlite" "$scratch/restored"
(cd "$scratch/restored" && python3 -E -B -m jarvis.tests.check_restored --verify-restored)
test "$before" = "$(sha256sum "$scratch/backup.sqlite")"
chat '{"message":"/chercher notefixtureapres"}' |
  python3 -c 'import json, sys; sys.exit(json.load(sys.stdin)["reply"] != "notefixtureapres")'
chat '{"message":"/chercher notefixturerestauree"}' |
  python3 -c 'import json, sys; sys.exit("notefixturerestauree" in json.load(sys.stdin)["reply"])'
printf '%s\n' 'Sauvegarde du service systemd et restauration indépendante vérifiées.'

# Installer une version approuvée fictive et lire la base de cette version sous systemd.
sudo install -d -m 0700 -o jarvis-staging -g jarvis-staging /var/lib/jarvis-reviewed
review=/var/lib/jarvis-reviewed
printf '{"artifact_sha256":"%s","changed_files":["jarvis/index.html"],"tests_passed":true,"security_passed":true,"scenarios":{"health":{"latency_ms":1,"cost_cents":0}}}\n' "$digest" > "$scratch/approval.json"
sudo install -m 0600 -o jarvis-staging "$scratch/approval.json" "$review/approval.json"
sudo install -m 0600 -o jarvis-staging "$scratch/jarvis.tar" "$review/package.tar"
sudo install -m 0600 -o jarvis-staging "$scratch/backup.sqlite" "$review/backup.sqlite"
(cd /opt/jarvis-staging
 sudo -u jarvis-staging /usr/bin/python3 -B -m jarvis.server.staging_release --root "$review" prepare \
  --archive "$review/package.tar" --backup "$review/backup.sqlite" --baseline "$review/approval.json" \
  --candidate "$review/approval.json" --allow-file jarvis/index.html --approved-sha256 "$digest"
 sudo -u jarvis-staging /usr/bin/python3 -B -m jarvis.server.staging_release --root "$review" select \
  --approved-sha256 "$digest" --expected-current none)
chat_key=reviewed-fixture-no-real-secret
sudo install -m 0600 /dev/null /etc/jarvis/reviewed.key
printf '%s\n' "$chat_key" | sudo tee /etc/jarvis/reviewed.key >/dev/null
sudo install -m 0644 jarvis/deploy/systemd/jarvis-reviewed.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start jarvis-reviewed.service
base=http://127.0.0.1:8767
curl -fsS --noproxy '*' --retry 8 --retry-connrefused --retry-delay 1 --max-time 2 "$base/health"
chat '{"message":"/chercher notefixtureavant"}' |
  python3 -c 'import json, sys; sys.exit(json.load(sys.stdin)["reply"] != "notefixtureavant")'
chat '{"message":"/chercher notefixtureapres"}' |
  python3 -c 'import json, sys; sys.exit("notefixtureapres" in json.load(sys.stdin)["reply"])'
printf '%s\n' 'Version sélectionnée et base de recette vérifiées sous systemd.'
