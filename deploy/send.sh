#!/usr/bin/env bash
set -euo pipefail
: "${SSH_HOST:?Missing SSH_HOST}" "${SSH_PORT:?Missing SSH_PORT}" "${SSH_USER:?Missing SSH_USER}" "${SSHPASS:?Missing SSH_PASSWORD}"
[[ $SSH_PORT =~ ^[0-9]+$ && $GITHUB_SHA =~ ^[0-9a-f]{40}$ ]]
umask 077
mkdir -p ~/.ssh
known=~/.ssh/known_hosts_chatbot
policy=yes
if [[ -n ${SSH_KNOWN_HOSTS:-} ]]; then
  known=$(mktemp)
  printf '%s\n' "$SSH_KNOWN_HOSTS" > "$known"
elif [[ ! -s $known ]]; then
  policy=accept-new
fi
remote="set -eu; umask 077; mkdir -p ~/Desktop/docker/llm-chatbot; cd ~/Desktop/docker/llm-chatbot; tmp=\$(mktemp -d); trap 'rm -rf -- \"\$tmp\"' EXIT; tar -xf - -C \"\$tmp\"; bash \"\$tmp/deploy/remote.sh\" \"\$tmp\" $GITHUB_SHA"
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
git archive HEAD backend frontend data deploy requirements.txt docker-compose.yml .dockerignore .env.example | tar -xf - -C "$stage"
printf '%s' "${OPENAI_API_KEY:-}" > "$stage/.key"
tar -C "$stage" -cf - . | sshpass -e ssh -T -o ConnectTimeout=20 -o ServerAliveInterval=30 \
  -o HashKnownHosts=yes -o UserKnownHostsFile="$known" -o StrictHostKeyChecking="$policy" \
  -p "$SSH_PORT" "$SSH_USER@$SSH_HOST" "$remote"
