#!/usr/bin/env bash
set -euo pipefail
umask 022
root="$HOME/Desktop/docker/llm-chatbot"
mkdir -p "$root"
cd "$root"
docker compose version
docker info >/dev/null
command -v crontab >/dev/null
if [[ ! -d repo/.git ]]; then
  git clone --single-branch -b deploy-ready https://github.com/rigizer/llm-chatbot.git repo
fi
if [[ ! -f .env ]]; then
  install -m 600 repo/.env.example .env
  sed -i 's/^PORT=.*/PORT=18080/' .env
fi
docker network inspect llm-chatbot-proxy >/dev/null 2>&1 || docker network create llm-chatbot-proxy
install -m 700 repo/deploy/update.sh update.sh
bash update.sh
job='*/5 * * * * cd "$HOME/Desktop/docker/llm-chatbot" && /bin/bash update.sh >> deploy.log 2>&1'
existing=$(crontab -l 2>/dev/null || true)
if ! grep -Fqx "$job" <<< "$existing"; then
  printf '%s\n%s\n' "$existing" "$job" | crontab -
fi
