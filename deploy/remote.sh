#!/usr/bin/env bash
set -euo pipefail
stage=$1
sha=$2
exec 9>.update.lock
flock -w 90 9
docker compose version
docker network inspect rigizer >/dev/null
if [[ ! -f .env ]]; then
  cp "$stage/.env.example" .env
fi
if [[ -s $stage/.key ]]; then
  key=$(cat "$stage/.key")
  [[ $key =~ ^[a-zA-Z0-9_.-]+$ ]] || { echo 'Invalid API key format'; exit 1; }
  sed '/^OPENAI_API_KEY=/d' .env > "$stage/newenv"
  printf '\nOPENAI_API_KEY=%s\n' "$key" >> "$stage/newenv"
  mv "$stage/newenv" .env
fi
rm -f "$stage/.key"
chmod 600 .env
chmod -R a+rX "$stage/data"
install -m 600 .env "$stage/.env"
previous=$(readlink active || true)
mkdir -p releases
release=$(mktemp -d "releases/$sha.XXXXXX")
mv "$stage" "$release/app"
compose() {
  docker compose -p llm-chatbot -f "$1/docker-compose.yml" -f "$1/deploy/production.yml" up -d --build --wait --wait-timeout 180
}
verify() {
  docker inspect -f '{{if index .NetworkSettings.Networks "rigizer"}}rigizer{{end}}' llm-chatbot-chatbot-1 | grep -x rigizer || return 1
  docker compose -p llm-chatbot -f "$1/docker-compose.yml" -f "$1/deploy/production.yml" exec -T chatbot python -c '
import json, sys, urllib.request
print("Python", sys.version.split()[0])
assert sys.version_info[:2] == (3, 14)
health = json.load(urllib.request.urlopen("http://localhost:8000/health", timeout=10))
print(health)
assert health["chunks"] > 0
'
}
if compose "$release/app" && verify "$release/app"; then
  ln -sfn "$release/app" active
  echo "$sha" > current
  echo "Deployed $sha"
  if [[ $previous == releases/*/app && -d $previous ]]; then
    rm -f "$previous/.env"
  fi
else
  if [[ -n $previous ]]; then compose "$previous"; fi
  exit 1
fi
