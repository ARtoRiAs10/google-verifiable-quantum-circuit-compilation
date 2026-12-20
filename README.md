# Google Quantum AI — Verifiable Quantum Circuit Compilation

![Python](https://img.shields.io/badge/Python-3.12-blue)
![License](https://img.shields.io/badge/License-Apache_2.0-green)
![Kaggle](https://img.shields.io/badge/Kaggle-Google%20Quantum%20AI-20BEFF)
![Best public score](https://img.shields.io/badge/Public%20score-33.64823-brightgreen)

Production-style research workspace for the **Google Quantum AI Verifiable Quantum Circuit Compilation** competition. It reconstructs, audits, and automates the public frontier across the three benchmark tasks:

| task | best public component | qubit | cost |
|---|---:|---:|---:|
| invsqrt | `25090d7b9d85` | 36 | `60,049.040911` |
| DQI | `480869d9e6ed` / `52c16613d889` | 900 | `~304.97B` |
| DF-THC chemistry | `8be771c31ca7` + 15 loaders | 405 | `244,110,047.132` |

**Best verified public submission:** `33.64823` (submission `60171977`), up from `33.64708`.

## What is inside

- `google-verifiable-quantum-circuit-compilation/` — official starter integration, local optimizer, notebooks, strategy and verified submission metadata.
- `loaderlab/` — truth-table / XAG / loader-analysis toolkit: bit-packed GF(2) truth tables, replay checks, exact loader anatomy, headroom counting, perturbation tests, error-budget sensitivity, and exact refit analysis.
- `quantum_reverse/` — C++ all-input invsqrt audit (`1,782` static Toffoli-like gates over all `3,133,452` inputs; rare-gate edit search), public-generator reverse-engineering notes, negative-results references.
- `automation/` — daily frontier update + submission pipeline, scheduler scripts/systemd units, sanitized repository builder, and publication script.
- `docs/` — research reading list and XAG loader compiler software specification.

## Key technical findings

1. **Chemistry loader anatomy**: public slot0 uses `244 CCX = 147 cached workspace ANDs + 97 streamed output products`; `11 selection + 35 word + 82 workspace = 128` qubits; max live workspace `82`.
2. **Headroom measurement**: parameter-information estimate ≈`1.104x` constraints; perturbation tests show dense controls and essentially no local redundancy; public audits report the cleanliness/merge floor.
3. **Error budget**: baseline chemistry sits at the `20 mHa` boundary with `lambda_eff = 46.86214`; refit/approximation exchange rates were measured and logged.
4. **invsqrt audit**: bit-packed simulation over all legal inputs reproduced official mean Toffoli count (`1431.31` vs `1431.89`); 56 rare-gate edits tested, `0/56` passed all-input functional checks.
5. **DQI & chemistry lineage**: documented public frontier circuit lineages, HMR/measurement-based uncomputation, phase fixups, and safe zero-failure DQI variants.

## Quick start

```bash
cd google-verifiable-quantum-circuit-compilation
python -m venv .venv && source .venv/bin/activate
pip install numpy scipy
export PYTHONPATH=/path/to/verifiers:/path/to/kickmix_engine
python loaderlab/tests/test_loaderlab.py
```

Dry-run the daily frontier builder (requires Kaggle API token in env):

```bash
export KAGGLE_API_TOKEN='...'
python automation/quantum_daily_pipeline.py --dry-run
```

Run the daily updater once:

```bash
python automation/quantum_daily_pipeline.py --daily-target 2
```

## Daily automation

`automation/quantum_daily_pipeline.py`:

1. scans newest public competition kernels;
2. downloads the latest `manwithacat/vqcc-apache-public-picks` dataset;
3. selects best public circuit per task with hash checks via the dataset's `vqcc_picks.py`;
4. builds required-name `submission.zip` with 18 members;
5. updates `automation/state/quantum_daily_status.ipynb` and state JSON;
6. submits until at least **2 verified submissions per UTC day** exist (bounded by Kaggle limits);
7. commits/pushes updated state when configured.

Scheduler helpers: `automation/install_scheduler.sh`, `automation/systemd/`, and `automation/daily_loop.sh`.

## Security & reproducibility

- No API tokens, credentials, private keys, `.env` files, or large data archives are committed.
- See `SECURITY.md` for reporting and safe-use policy.
- All third-party public circuit lineages are credited in `NOTICE` and the experiment trace.
- Circuit outputs have hashes recorded in the state files; daily submission logs include submission refs and public scores.

## Citation / attribution

This workspace builds on public Apache-2.0 / CC0 competition artifacts and the official competition verifier and starter kit. See `NOTICE` for lineage credits. Original code in this repository is released under Apache-2.0.
