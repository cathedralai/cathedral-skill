#!/bin/bash
# Runs one command as the box user with the sealed secrets in its environment.
# Secrets come from /run/secrets (sealed to this attested guest); nothing is written to disk.
set -euo pipefail
export HOME=/workspace/home
[ -r /run/secrets/claude_oauth_token ] && export CLAUDE_CODE_OAUTH_TOKEN="$(cat /run/secrets/claude_oauth_token)"
[ -r /run/secrets/github_token ] && export GH_TOKEN="$(cat /run/secrets/github_token)"
cd "$HOME"
if [ -n "${GH_TOKEN:-}" ]; then
  git config --global credential.helper '!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f' >/dev/null
fi
exec "$@"
