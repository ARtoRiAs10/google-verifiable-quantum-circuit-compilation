#!/usr/bin/env bash
set -euo pipefail
ROOT="/home/ubuntu/main_GA/kaggle"
PY="$ROOT/.venv/bin/python"
SCRIPT="$ROOT/automation/quantum_daily_pipeline.py"
mkdir -p "$ROOT/automation/logs"
if ! command -v crontab >/dev/null 2>&1; then
  echo "crontab not available; use automation/systemd or run manually/schedule externally"
  exit 0
fi
TMP="$(mktemp)"
crontab -l 2>/dev/null > "$TMP" || true
grep -v "automation/quantum_daily_pipeline.py" "$TMP" > "${TMP}.new" || true
cat >> "${TMP}.new" <<EOF
CRON_TZ=UTC
0 6,18 * * * source "\$HOME/.kaggle/env" && cd $ROOT && $PY $SCRIPT --push >> $ROOT/automation/logs/cron.log 2>&1
EOF
crontab "${TMP}.new"
rm -f "$TMP" "${TMP}.new"
echo "installed crontab:"
crontab -l | grep -A1 -B1 quantum_daily_pipeline || true
