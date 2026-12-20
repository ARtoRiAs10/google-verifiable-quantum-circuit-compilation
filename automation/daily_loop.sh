#!/usr/bin/env bash
set -u
ROOT="/home/ubuntu/main_GA/kaggle"
LOG="$ROOT/automation/logs/daemon.log"
mkdir -p "$ROOT/automation/logs"
while true; do
  if [ -f "$HOME/.kaggle/env" ]; then source "$HOME/.kaggle/env"; fi
  cd "$ROOT" || exit 1
  echo "[$(date -u +%FT%TZ)] daily loop tick" >> "$LOG"
  "$ROOT/.venv/bin/python" "$ROOT/automation/quantum_daily_pipeline.py" --repo "$ROOT/_github_repos/kaggle-competitions-private" --push >> "$LOG" 2>&1 || true
  # Run every 6 hours; pipeline itself caps at 2 submissions per UTC day.
  sleep 21600
done
