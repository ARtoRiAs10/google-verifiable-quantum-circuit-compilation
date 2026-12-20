#!/usr/bin/env bash
set -euo pipefail
# Publish sanitized local repos to the ARtoRiAs10 GitHub account.
# Requires a GitHub API token for ARtoRiAs10 in GH_TOKEN_ARTOIS10 (or GH_TOKEN).
# Git push uses the SSH key ~/.ssh/id_ed25519_LABEL (configured as ARtoRiAs10).
USER="ARtoRiAs10"
ROOT="/home/ubuntu/main_GA/kaggle"
REPOS="$ROOT/_github_repos"
: "${GH_TOKEN_ARTOIS10:=${GH_TOKEN:-}}"
if [ -z "$GH_TOKEN_ARTOIS10" ]; then
  echo "ERROR: set GH_TOKEN_ARTOIS10 to an API token for GitHub account $USER" >&2
  exit 1
fi
export GH_TOKEN="$GH_TOKEN_ARTOIS10"
publish() {
  local name="$1" vis="$2"
  local dir="$REPOS/$name"
  [ -d "$dir/.git" ] || { echo "missing repo $dir" >&2; return 1; }
  if ! gh repo view "$USER/$name" >/dev/null 2>&1; then
    gh repo create "$USER/$name" "--$vis" --description "Kaggle competition production workspace: $name" >/dev/null
  fi
  git -C "$dir" config user.name "$USER"
  git -C "$dir" config user.email "gauravkum2002@gmail.com"
  git -C "$dir" remote remove origin 2>/dev/null || true
  git -C "$dir" remote add origin "git@github.com:$USER/$name.git"
  GIT_SSH_COMMAND="ssh -i $HOME/.ssh/id_ed25519_LABEL -o IdentitiesOnly=yes" git -C "$dir" push -u origin main
  echo "published $USER/$name ($vis)"
}
publish kaggle-competitions-private private
for n in google-verifiable-quantum-circuit-compilation playground-s6e12-employee-attrition name-that-llm nfl-big-data-bowl-2027 petfinder-ai-fur-good physical-engineerings-last-exam; do
  publish "$n" public
done
