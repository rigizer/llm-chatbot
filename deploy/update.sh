#!/usr/bin/env bash
set -euo pipefail
cd "$HOME/Desktop/docker/llm-chatbot"
exec 9>.update.lock
flock -n 9 || exit 0
git -C repo fetch -q origin deploy-ready
sha=$(git -C repo rev-parse FETCH_HEAD)
previous=$(cat current 2>/dev/null || true)
[[ "$sha" != "$previous" ]] || exit 0
git -C repo merge --ff-only "$sha"
chmod -R a+rX repo/data
install -m 600 .env repo/.env
compose() {
  docker compose -p llm-chatbot -f repo/docker-compose.yml -f repo/deploy/production.yml "$@"
}
if ! compose up -d --build --wait --wait-timeout 150; then
  if [[ -n "$previous" ]]; then
    git -C repo switch --detach "$previous"
    compose up -d --build --wait --wait-timeout 150
  fi
  exit 1
fi
echo "$sha" > current
echo "$(date -Is) deployed $sha"
