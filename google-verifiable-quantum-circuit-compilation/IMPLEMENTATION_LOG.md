# Implementation Log — Google Quantum AI / Verifiable Quantum Circuit Compilation

This is a structured decision log (what was done, evidence, why). It records the reasoning behind implementation choices rather than private raw chain-of-thought.

## Sources inspected
- Overview: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview
- Data: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data
- Evaluation: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview/evaluation
- Rules: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/rules
- Code list: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/code?sort=votes
- Discussion: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/discussion
- Official starter kit dataset: `sohier/verifiable-circuit-compilation-starter-kit`

## Step-by-step log

### Step 1 — Page access method
- **Action:** Direct `curl` to Kaggle returned only a 6 KB JS shell; API endpoints for competition data returned `401 Unauthenticated`. Used `r.jina.ai/<url>` reader endpoint to fetch rendered page content.
- **Why:** Kaggle is client-rendered and competition data is auth-gated. Reader endpoint gives public rules/data/discussion content without credentials.

### Step 2 — Extract the exact scoring rules
- **Action:** Read Data page and `verifier/score.py` from starter kit.
- **Findings:** Three tasks with separate cost functions:
  - `invsqrt`: qubits × Toffoli-equivalents.
  - `dqi`: `R(ε+) × Q² × T` (failures allowed, penalized through repetition factor).
  - `dfthcsos`: `λ_eff × T_total × Q_total`, `λ_eff = sqrt(E_gap(2Λ − E_gap))`; hard gates: ≤128 qubits per ANGLE circuit, error ≤20 mHa, `Λ > 49.0`, `E_gap > 3.914898` Ha, gap domain.
- **Decision:** Build optimization around the exact verifier, not a guessed metric.
- **Why:** Every circuit change reseeds Fiat–Shamir fuzz tests; only exact verifier results are trustworthy.

### Step 3 — Download official starter kit
- **Action:** Downloaded `https://www.kaggle.com/api/v1/datasets/download/sohier/verifiable-circuit-compilation-starter-kit` (161 MB zip, 464 MB unpacked).
- **Decision:** Unzipped into `starter_kit/` while excluding duplicate top-level `FeMoCo76o113e.fcidump`/`.fixed_shifts.npz` (internal copies already included), and flattened nested `starter_kit/starter_kit/`.
- **Why:** Save disk and keep import paths consistent with official repo root.

### Step 4 — Local environment
- **Action:** System Python is PEP 668 managed and lacked SciPy; created project venv `.venv` and installed `numpy`, `scipy`, `kickmix`, then `attrs` and `qualtran` after a missing-module error.
- **Why:** Isolate dependencies, reproduce Kaggle behavior locally. `kickmix` is on PyPI (also noted in pinned discussion); `qualtran` is required by `dfthc/build_angle_k.py` to build QROM bloqs.

### Step 5 — Baseline factorization check
- **Action:** Ran `starter/task1_factorization/check_factorization.py Fe2S2-20o30e`.
- **Observed:** `R,B,C,N = 15,20,20,20`; `error_2 = 10.0191 mHa` (gate 20); `Lambda = 37.852`; `E_gap = 0.806994`; `lambda_eff = 7.774407`; passes all gates.
- **Decision:** Use `Fe2S2-20o30e` as fast local development system.
- **Why:** `FeMoCo76o113e` has N=76 and a 128 MB integral file; circuit simulation is orders of magnitude heavier. Fast system lets us validate pipeline changes before running the real target.

### Step 6 — Baseline circuit build
- **Action:** Built `Fe2S2` with `--tree log_depth --brot 16 --batch-size 5`.
- **Observed:** 4 circuits, max ANGLE width 97 qubits (≤128), Toffoli = 5096, qubits = 412, score = `1.63223e7`, `lambda_eff = 7.774184`.
- **Decision:** Treat this as local reference baseline.
- **Why:** Confirms build/verify/score/package pipeline works end to end.

### Step 7 — Write local optimizer and fix API mismatch
- **Action:** Created `optimize.py` with fast proxy sweep (accuracy + lambda_eff only) then exact circuit build of the best candidate.
- **Issue:** `verifier.reference.load_factorization` returns `params` only, while `starter...solution_io.read_factorization` returns `(params, saved_values)`. Fixed by using `read_factorization`.
- **Why:** Avoid building circuits for every parameter combination (17 s each) when exact accuracy/lambda check is ~1–2 s.

### Step 8 — Quick sweep result
- **Action:** Ran `--quick` on `Fe2S2`: 12 proxy configs, then built best.
- **Observed:** `path` tree + `brot=12` + `floor` gave proxy `7.73719` and exact score `1.01396e7` (about 38% lower than log_depth/brot16/J5 baseline), error_2 = 16.365 mHa (still below 20 mHa gate).
- **Decision:** Use proxy sweep → exact build on top candidate; default notebook grid small; full target/system enabled by env vars.
- **Why:** Captures most ranking signal cheaply; avoids timeout. `floor` at lower precision reduces circuit size/lambda but uses error-budget margin; must stay under 20 mHa.

### Step 9 — Notebook design decisions (`notebook.ipynb`)
- Auto-detect starter kit and competition data from `/kaggle/input` candidates; allow local paths.
- Install `kickmix`/`attrs`/`qualtran` if missing (PyPI fallback).
- Default `SYSTEM=Fe2S2-20o30e` so notebook always finishes; `SYSTEM=FeMoCo76o113e` and `RUN_FULL_GRID=1` for real submission run.
- Sweep `brot`/tree/rounding by exact proxy, then try several `J` values with exact circuit build.
- Package `submission.zip` with optimized `dfthcsos/` and reference `invsqrt.kmb`/`dqi.kmb` when `sample_submission/` is present; graceful fallback otherwise.
- **Why:** Deliver a runnable Kaggle notebook under 9 h that produces a valid submission artifact, not just analysis.

### Step 10 — Public intel incorporated
- Top public leaderboard ~33.64708; top notebooks ~33.64372; themes: invsqrt “18-unit step”, DQI coset/window decoding, DFTHC chemistry refits, measurement-based uncomputation, carry-save adders.
- **Decision:** Strategy prioritizes `dfthcsos` deterministic sweep now; invsqrt/dqi need gadget/decoder search next.

## Current status
- ✅ Official starter kit extracted and working.
- ✅ Exact baseline and circuit build reproduced.
- ✅ Local optimizer ran and improved Fe2S2 score from `1.63223e7` to `1.01396e7`.
- ✅ Kaggle notebook and STRATEGY.md created.
- ⏳ Not yet run on `FeMoCo76o113e` (requires long build/full integrals) or improved invsqrt/dqi.
- ⏳ Submission must be downloaded from Kaggle `/kaggle/working/submission.zip` (no Kaggle auth here to submit directly).

## Next steps / rationale
1. Run `SYSTEM=FeMoCo76o113e RUN_FULL_GRID=1` on Kaggle CPU (or GPU not useful for circuit simulation) within 9 h; log exact score.
2. Implement custom sparse QROM / QROAM variants and test qubit cap ≤128.
3. Implement invsqrt interval-proof checker and arithmetic gadget variants.
4. Implement DQI decoder variants and optimize `R(ε+) × Q² × T` jointly.
