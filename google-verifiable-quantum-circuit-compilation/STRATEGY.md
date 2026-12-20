# Google Quantum AI — Verifiable Quantum Circuit Compilation

## 1. What the competition actually scores
Source: competition Data page + `verifier/score.py` in the official starter kit.

Three independent circuit tasks; lower cost is better. The leaderboard is a function of the cost of the submitted circuits relative to the reference (reference sample submission scores 1.0).

| Task | Contract | Cost function |
|---|---|---|
| `invsqrt` | Apply phase `exp(2πi / sqrt(x))` to 22-bit `x` for all `x in [1, 3133452]` within `2^-24/sqrt(x)` turns, restoring inputs/ancillas | `qubits × Toffoli-equivalents` (`T` gates /4, rotations priced) |
| `dqi` | Reversible Reed–Solomon `RS(4095,4025)` syndrome decoder over `GF(2^12)`: restore `S0..S69` from `E0..E4094` and phase by `(-1)^Σ popcount(e_j & M_j)` | `R(ε+) × Q² × T`; failures allowed but raise repetition factor `R` |
| `dfthcsos` | FeMoCo block-encoding: factorized Hamiltonian + Givens angle-loading circuits (`angle_k_*.kmb`), plus `submission.npz` | `λ_eff × T_total × Q_total`, where `λ_eff = sqrt(E_gap(2Λ−E_gap))` |

Hard gates:
- `dfthcsos`: ≤128 qubits per ANGLE circuit; Hamiltonian error ≤20 mHa; `Λ > 49.0`; `E_gap > 3.914898` Ha; gap in `(0, 2Λ)`.
- Any change to a circuit changes the Fiat–Shamir test seed, so correctness is fuzz-tested on every submission.

## 2. Public leaderboard intel (dec 2026)
- Top public score plateau: **~33.64708** (top notebooks ~33.64372–33.64708).
- Public notebooks: `vqcc-33-643-explained-circuits-costs-lineage`, `vqcc-two-adders-earlier-lb-33-64708`, `vqcc-verifier-audited-sota-portfolio`, `vqcc-33-64372-two-window-dqi-coset-dfthc`.
- Public discussion themes: invsqrt "18-unit step", newer DQI files, DFTHC chemistry refits, fewer Toffolis via measurement-based uncomputation, weight-sharing/carry-save addition, and dead ends (loaders/shapes/DQI peak).
- Pinned posts: "How to get started + Official Discord", "kickmix is now on PyPI", prize eligibility on circuit generators/open-source reuse.

## 3. Strategy to reach top 10
### 3.1 Infrastructure first (1–2 h)
1. Reproduce reference verifiers exactly (`verifier/` from starter kit + competition `verifiers/`).
2. Build a fast **local scorer harness** (CPU, mainly single-core) and a **parameter leaderboard** file. Keep every improvement unit-tested for contract compliance.
3. Snapshot a valid full submission early (reference `invsqrt.kmb`, `dqi.kmb` + baseline `dfthcsos/`) so we always have a scoring anchor.

### 3.2 `dfthcsos` (highest-leverage deterministic optimization, can run in Kaggle 9 h)
- Start from provided FeMoCo76 factorization (and optionally retrain factorization with JAX/Optax on GPU if time allows).
- Sweep `brot` (precision), Givens tree (`path` vs `log_depth`), batch size `J`, rounding (`nearest`/`floor`). Objective is `λ_eff × T × Q`; precision can often drop until right before the 20 mHa gate.
- Optimize QROM selection: `Q_total` is dominated by shared temp; choose `J` to fit workspace while keeping Toffolis low. Hardware-plane post-processing and zero-control/carry optimizations can cut circuit Toffolis.
- Use always-on **measurement-based uncomputation** (measure scratch bit, phase-fix via cheap gate) instead of uncomputing with Toffolis (halves many AND costs).

### 3.3 `invsqrt` (bottom-up arithmetic circuit)
- Reference uses fixed-point inverse sqrt with Newton iteration; cheaper circuits come from better piecewise-linear/quadratic initial approximation + fewer Newton steps or table-based LUT with QROM + interpolation.
- Reversible 22-bit squaring/reciprocal arithmetic using schoolbook/karatsuba tradeoffs and measurement-based uncomputation.
- All phases must stay within `2^-24/sqrt(x)`: use interval/ULP analysis over all 3,133,452 inputs, then fuzz test.
- Explore gadget synthesis/search (e.g. automated rewrite search over Toffoli networks, carry-save adders, lookup table compression) with kickmix cost as reward.

### 3.4 `dqi` (Reed–Solomon decoder)
- DQI tolerates failures: tune the decoder to accept a slightly higher failure rate if `R` grows slower than `T`/`Q` drops.
- Use syndrome-only decoder (Berlekamp–Massey / extended Euclid / Peterson–Gorenstein–Zierler depending on error count) and share scratch registers across errors; eliminate full `E` restoration using measurement-based phase kickback.
- Public intel says "two-window DQI coset" is a strong direction: split decoding windows / parallelize with low-depth repeated blocks.
- Track `ε+`, `Q_total`, `T` jointly; an optimization that reduces `T` but increases `Q` may be net negative because cost is `R × Q² × T`.

### 3.5 9-hour Kaggle budget plan
| Slice | Task |
|---|---|
| 0:00–0:30 | Load competition data/starter kit, install `kickmix`, verify reference submission, establish baseline score |
| 0:30–3:30 | `dfthcsos` sweep (brot/tree/J/rounding) + factorization refit if GPU available |
| 3:30–5:30 | `invsqrt` arithmetic optimization + exhaustive phase check on CPU |
| 5:30–7:30 | `dqi` decoder variants + failure-rate tradeoff sweep |
| 7:30–8:30 | Assemble full `submission.zip`, verify shape/format and hash-check |
| 8:30–9:00 | Save notebook version, logs and best submission; stop in time |

## 4. Deliverables in this folder
- `notebook.ipynb`: Kaggle-ready notebook. Detects `/kaggle/input` data, runs baseline check, sweeps `dfthcsos` parameters (lightweight default grid), builds best circuits, and packages `submission.zip` with baseline `invsqrt.kmb`/`dqi.kmb` if present.
- `starter_kit/`: official starter kit (already downloaded, 321 MB) including verifiers and baseline factorizations.
- `optimize.py`: standalone local runner mirroring the notebook logic for fast tests without Kaggle.

## 5. First baseline measured locally
```
Fe2S2-20o30e baseline:
  error_2 = 10.0191 mHa (gate 20)
  Lambda = 37.851977 Ha
  E_gap = 0.806994 Ha
  lambda_eff = 7.774407
Fe2S2 log_depth, brot=16, J=5:
  Toffoli = 5096, qubits = 412, score = 1.63223e+07 (all gates pass)
```
