# Daily quantum frontier pipeline

`quantum_daily_pipeline.py` is a production-oriented daily automation script for the
Google Quantum AI `Verifiable Quantum Circuit Compilation` competition.

## What it does

1. Queries Kaggle for the newest public kernels in the competition (metadata scan; arbitrary
   third-party code is never executed automatically).
2. Downloads the latest `manwithacat/vqcc-apache-public-picks` dataset.
3. Uses the dataset's own `vqcc_picks.py` to select the best public circuit per task with hash
   checks and computes the projected geometric mean.
4. Builds a required-name `submission.zip` with exactly 18 members:
   `invsqrt.kmb`, `dqi.kmb`, 15 `dfthcsos/angle_k_*.kmb`, and `dfthcsos/submission.npz`.
5. Updates `automation/state/quantum_daily_status.ipynb` and `quantum_daily_state.json`.
6. Checks Kaggle daily submission limits and submits until the day has at least **2** verified
   submissions (bounded by the account/competition daily limit), logging every submission ref/status.
7. Optionally commits and pushes the updated state notebook/state JSON.

## Run

```bash
# dry run (recommended first)
cd /home/ubuntu/main_GA/kaggle
KAGGLE_API_TOKEN=... .venv/bin/python automation/quantum_daily_pipeline.py --dry-run

# real run (at least 2 submissions/day; requires KAGGLE_API_TOKEN in environment)
KAGGLE_API_TOKEN=... .venv/bin/python automation/quantum_daily_pipeline.py
```

For cron/automatic use, keep credentials outside the repository:

```bash
install -d -m 700 ~/.kaggle
# create ~/.kaggle/env with: export KAGGLE_API_TOKEN='...'
chmod 600 ~/.kaggle/env
```

## Schedule (twice daily, UTC)

Use `automation/install_scheduler.sh`, or add to crontab:

```cron
CRON_TZ=UTC
0 6,18 * * * source "$HOME/.kaggle/env" && cd /home/ubuntu/main_GA/kaggle && /home/ubuntu/main_GA/kaggle/.venv/bin/python automation/quantum_daily_pipeline.py --push >> automation/logs/cron.log 2>&1
```

The script itself guarantees at least **2 submissions per UTC day**: the first invocation submits
until the daily target is met; later invocations see the count and skip. The competition allows up
to 5/day, and this defaults to a target of 2/day for safety.
