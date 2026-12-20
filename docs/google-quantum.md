# Google Quantum AI — Verifiable Circuit Compilation: experiment trace

## 1. Ground truth / scoring (verified from official verifiers)
Score = geometric mean over three independent task ratios = `(ref_i/cost_i * ref_dqi/cost_dqi * ref_chem/cost_chem)^(1/3)`.
Reference costs (from competition/verifier):
- invsqrt `2,076,774.233715282`; cost = `Q * (mean Toffoli + 0.25*T)`.
- DQI `24,439,463,583,672.93`; cost = `R(ε+) * Q^2 * T` (failures increase repetition factor).
- dfthcsos `3,355,599,588.3155365`; cost = `λ_eff * T_total * Q_total`; hard gates: `Q_angle ≤ 128` per ANGLE circuit,
  `error_1 ≤ 20 mHa`, `error_2 ≤ 20 mHa`, `Λ > 49.0`, `E_gap > 3.914898`, `0 < E_gap < 2Λ`.

Current best portfolio (92b / public frontier):
- invsqrt `6b4fea0d`: cost `60,058.0240943` (Q36, two-adders-earlier line)
- DQI `52c16613`: cost `304,972,132,671.95` (Q~890, two-window coset; zero-failure variant `480869d9` cost slightly higher)
- chemistry `42370b3f` cost `244,110,052.711`, updated to `92b0162b6037` cost `244,110,051.0958`, Dennis refit
  `244,110,051.09198` (tiny `-0.0038`).
- Local geometric mean: `33.646875606` (42370) → `33.646875681` (92b) → `33.6468756817` (Dennis).
- Public LB score displayed `33.64708`; target silver cited by user `34.16`.
- Score sensitivity: to reach 34.16 from 33.64708 needs product `T*λ*Q` (invsqrt/DQI fixed) reduce by
  `(34.16/33.64708)^3 = 1.0464` (about **4.64%** reduction in chemistry cost, or equivalent across tasks).
  Current chemistry cost 244.11M → target ≤ ~233.3M with other tasks unchanged. Public top teams are at 34.1–36.8;
  their edge is private/new factorization+coding work not present in public circuit pools.

## 2. Experiments completed
### 2.1 Local infrastructure and verifier reproduction
- Extracted official starter kit, ran Fe2S2 baseline; exact circuit build and verifier reproduced.
- Wrote `optimize.py` (proxy `error_1/error_2/Λ/E_gap/λ_eff` sweep → exact circuit build).
- Fe2S2 baseline `1.63223e7`; quick sweep `log_depth/brot12/floor` `1.01396e7` (~38% lower).
- Verified local Python 3.12 + installed `kickmix` (cp312) works with official `dfthcsos`/`dqi`/`invsqrt` verifiers;
  official verifier locally ran on all three tasks. (Kaggle uses Python 3.13/kickmix cp313; local verifier matches.)
- Confirmed `dfthcsos` actual score = `λ_eff * T_total * Q_total` from verifier resources; read exact QROM/angle-word
  contract (`A=N+R*B`, `K=ceil(75/J)`, `brot` word width, selection bits `ceil(log2 A)`).

### 2.2 Public circuit harvesting and portfolio assembly
- Scanned `manwithacat/vqcc-apache-public-picks` (1042+ circuits) and `vqcc-apache-public-circuits`; top public picks:
  invsqrt `6b4fea0d` (60,058.024), DQI `52c16613` (304,972,132,671.95), chemistry best `92b0162b6037` (244,110,051.096).
- Built `submission.zip` via `artorias12/qcc-public-portfolio-builder`; verified hashes/verifier PASS and submitted:
  - **60116658** score **33.64708** (chem 42370, DQI 52c).
  - **60117883** score **33.64655** (safe DQI 4808; kept as safety fallback, not best).
  - **60127140** submitted `submission_92b.zip` with chem 92b; public score again **33.64708 COMPLETE** (5-decimal tie;
    underlying local score improved `33.646875606 → 33.646875681`).
- Found `mzishran` chemistry search output (`244,110,087.39` cost) was worse than frontier because it started from an
  older table with wider constraint margins; rejected by local official verifier.
- Found `hengck23` DQI iter014 cost `410.27B` (old), worse than current `304.97B`; rejected.
- New taobao/tie issue: current public LB rank is tie-dominated; exact sub-5-decimal improvements do not visibly move
  the score string but may improve hidden ordering slightly.

### 2.3 Circuit/resource analysis for the next step
Heuristic cost model (`SpinFreeData_V1`) calculations:
| shape (R,B,C,brot) | heuristic T | heuristic Q | persistent/temp | notes |
|---|---:|---:|---|---|
| 9,127,45,7 current | 6422 | 370 | 83 / 287 | current 92b; total T=12862, Q=405 with angle T=6440 |
| 9,112,46,7 (v5 target) | 6470 | 370 | 83 / 287 | B -15, C +1; angle address A=1084 (vs 1219) |
| 9,112,45,7 | 6392 | 370 | 83 / 287 | slightly lower heuristic T |
| 8,127,46,7 | 6094 | 369 | 82 / 287 | rank -1 |
| 9,127,45,6 | 6122 | 370 | 83 / 287 | brot -1 |
| 8,127,46,6 | 5794 | 369 | 82 / 287 | prior note target shape |
| 9,127,45,8 | 5390 | 657 | 83 / 574 | brot8 Q explodes to 657 → bad product |
- Angle circuit cost is dominated by 15 QROM loaders: current public table has `L=3,220` Toffoli/pass
  (`angles_toffoli = 2*3220 = 6440`), static magic per slot e.g. 244,239,205,...; static magic of baseline Qualtran
  circuits is ~1082/slot (much worse), public circuits are custom 128-qubit QROM compilers with 56–128 qubits and
  relation/code tricks.
- Batch size experiment: public choose `J=5`, `brot=7`, K=15, A=1219, selection bits=11; `J=6` baseline circuits use
  fewer qubits (63) but baseline compiler static Toffoli much worse; public loader qubits max 128 (hard cap).
- Target math: to hit 34.16 with fixed invsqrt/DQI, chemistry cost must drop 4.64%; if new shape 9,112,46,7 gives
  L≈2863/pass (public-efficient scaled to A=1084), then `T = 6470 + 2*2863 = 12196` (−5.2% T) → score ≈34.25.
  With open ThemBones compiler (BLTC kit) on dummy 1084-row table we measured `L=3427/pass` (per-slot 259,253,219,...),
  giving `T=13324` (+3.6% T); that path needs chemistry `λ_eff` to drop ≥8% (to ≤43.0) to reach 34.16. The open
  compiler is ~6% behind the public loader frontier, so optimized loader synthesis or lower λ is required.

### 2.4 Chemistry factorization / weight optimization experiments
- Public 92b factorization: R=9, B=127, C=45, brot=7; angle_words shape (1219,75), U (9,127,76), W (9,127,45),
  H2_I (9,45); metrics `error_1=0.01999999997`, `error_2=0.01999999997`, `Λ=282.432231`, `E_gap=3.914898000039`,
  `λ_eff=46.862141728`.
- Weight-only refinements by public teams: Dennis refit `244,110,051.09198` (our local PASS); Kozykappa `92b` baseline.
- Local CPU pruning test: B=112 top-weight per rank, fixed W/H2: initial e2 jumps 0.696 Ha; L-BFGS on W only (60 iters,
  analytic gradient) reduces e2 0.696→0.241, still far above 0.02 → **retraining U angles is required**.
- Training script in `_kaggle_kernels/vqcc_chem_r9b112_v2` (and variants) from previous work:
  - PyTorch fp64, packed Gram identity for e2, Givens-tree STE QAT for U angles (R*B*75), trainable W/H2_I,
    2-phase Adam (continuous → rounded STE), augmented penalty for e2≤0.0195, Λ>49.05, E_gap>3.9149;
    saves `submission.npz` when e2/floors acceptable.
  - Original running job config R9 B112 C46 brot7 max 2.5 h; we stopped/replaced with corrected versions.
- **Discovery / failure on error_1**: `evaluate_quantized_exact` recomputes one-body eigenvectors and encodes them
  naively; public 92b one-body words are optimized nonorthogonal/gauge rows (Gram off-diagonal up to 0.5; helper
  bit6 XOR bit5 is a pure low monomial of address, 0 bad high blocks) and naive encode gives e1≈0.106 (or 0.386 after
  B112 pruning), far above 0.02. Fixing one-body words to old public values and penalizing h1p difference did not work
  (h1p change ~3.6 Ha initial; eigenvalue gradients unstable near near-degenerate spectrum; local 16-step test
  diverged).
- **Coordinate descent on one-body angle words** (`/tmp/opt_onebody3.py`, fixed assignment + assignment refresh +
  exact delta formula; corrected suffix-matrix bug):
  - 92b h1p from naive encode: e1 `0.10645 → 0.054 → 0.036 → 0.033` in 3 sweeps (can likely reach <0.02 with more sweeps).
  - 92b h1p from stored words: `0.02000 → 0.0172 → 0.01619` (improves slack).
  - Pruned B112 h1p from naive: reduces `0.386 → 0.0985` and stalls (~0.098) → needs h1p also optimized jointly, not
    just words.
- **v5 job now running** (`artorias12/vqcc-chem-r9b112-v5`, started 19:27 UTC): R9 B112 C46 brot7, 120k steps,
  max 1.8h, warm-start from 92b factorization; saves submission when e2≤0.01995 and floors, intentionally ignoring
  e1 so we can post-process one-body words with coordinate descent against the trained h1p; then compile loaders.
- Prepared `/tmp/process_new_chem.py`: downloads/inspects new npz, computes h1p, optimizes one-body words with
  coordinate descent, rebuilds 15 angle circuits with BLTC ThemBones compiler (`builders.build`, brot7, J5),
  converts .kmx→.kmb, runs official verifier, reports score.

### 2.5 Compiler/tool reconstruction notes
- Public 92b loaders are brot7, J=5, A=1219, 11 selection + 35 word qubits, 128 qubits used, 3,220 Toffoli/pass.
- `syed3000/vqcc-own-circuit-portfolio` contains a full 8-bit 1,220-row generator (emitter + plans + provenance);
  hardcoded to 8-bit/1,220 rows/35 outputs; not directly reusable without adapting bit depth and planner.
- `manwithacat/bltc-kit` (Apache-2.0) has an open ThemBones compiler (`builders.thembones`) that **does** accept
  arbitrary `brot`/rows; measured on 92b table: slot0 269 vs published244; slot2 230 vs205; dummy 1084-row table:
  total L=3427/pass. `bltc/replay.py` exact loader checker and `emitter.py`/`descent.py`/`lambda_refit.py` available.
- `qwertykeypadapple/qcc-kernel-search-portfolio` has kernel-relation search/drivers for 8-bit Lera compiler;
  marculera compiler code itself is not accessible via current auth (403/not found), but `bltc-kit` provides a
  usable open compiler path.

## 3. Ideas tried / borrowed from other fields and latest work
- **Measurement-based uncomputation** (Gidney arXiv:1709.06648; Khattar & Gidney 2024) — used in loader/AND design.
- **GF(2) kernel-relation / block-design QROM planning** (matousakura, qwertykeypadapple, lightningv08, manwithacat)
  — cutting mixed ANF products; public loaders near floors (the BLTC theory note documents cache/rank floors).
- **Quantization-aware training (STE/QAT)** + **packed-symmetric Gram identity** for error_2 — GPU trainer reduces
  O(N^4) to O(RC*M) matrix multiplies; currently running v5.
- **Discrete coordinate descent / large-neighborhood search on angle words** — implemented for one-body error_1;
  works on fixed h1p, needs joint h1p adaptation for pruned shape.
- **Augmented Lagrangian / penalty optimization** for active constraints (error_2, Λ, E_gap) — in trainer; all three
  constraints are active at public frontier (e1/e2≈19.99999997 mHa, E_gap≈3.914898000039).
- **Low-rank tensor factorization / THC / DF-THC** — reducing rank R/B/C or brot is the intended lever; but loader
  cost and one-body quantization constrain feasible shapes.
- **Randomized/evolutionary circuit/word search**, **sign-gauge/helper-bit exploitation** — helper bit6 XOR bit5 is
  pure low monomial on 92b words; exploited by public compilers; possible research direction for 7-bit custom emitter.
- **Other optimization algorithms to test next**: L-BFGS/Adam on continuous angles with STE, simulated annealing on
  one-body words, integer/GF(2) exact coordinate descent for word tables, alternating minimization W/H2_I ↔ one-body
  words ↔ discrete loaders, block-coordinate descent with verifier-in-the-loop, multi-seed BLTC descent/staircase,
  and if needed adapting the open 8-bit Syed emitter to brot7/1,084 rows.

## 4. Current open threads
1. Wait for `vqcc-chem-r9b112-v5`; download `submission.npz`; inspect e2/λ/e1; run coordinate descent on one-body
   words; build loaders with BLTC ThemBones (and optionally search seeds/effort) and verify score. If λ drops ≥8%,
   could pass 34.16 even with ~3,427 L; if not, need better loader compiler or different shape (R9 B112 C45 / R8 B127
   C46 b7) with public-equivalent loaders (~2,900–3,100 L).
2. If v5 yields no valid candidate, test smaller R/B/C shape changes with e2/λ training on GPU (one job at a time)
   and/or use BLTC descent/resynthesis to lower new loaders; check whether one-body coordinate descent can reach
   ≤20 mHa on the trained h1p.
3. Keep monitoring pending NTT #60125107 and queued GGA fork; no new Quantum submissions until a strictly higher
   verified local/public score is ready (2 daily slots left).

## 5. Update 2026-12-19 22:15 UTC — v5 result, frontier economics, new training line

### 5.1 v5 GPU result (completed 21:16 UTC)
- `artorias12/vqcc-chem-r9b112-v5` finished COMPLETE, exit0, 51,602/120,000 steps, avg 121.6 ms/step,
  max_seconds 6480 hit during Stage A; no `submission.npz` saved (`best_feasible_lambda_eff=null`).
- Log diagnosis: Phase 1 continuous training ran 48,000 steps (40% step cap) before e2 reached 23.7 mHa; Phase 2
  STE QAT anneal only began at step48,000 with alpha ramping 0→1 over `0.30*steps=36,000`, so by step51,602 alpha
  was only0.10. Quantized eval therefore still saw rounded U mismatch e2≈285–300 mHa while continuous e2≈24–38 mHa.
  Saving condition required quantized e2≤0.01995; never reached. Lesson: phase schedule must put alpha=1 early
  (warm-start QAT) or use T7421 `msrc/quantize.py` progressive freezing/refit, not a late STE ramp.
- v5 output files: `train_summary.json`, `train_dfthc_sagemaker.py`, log, `femoco_ref_cache.npz`; no candidate npz
  to post-process.

### 5.2 New public frontier data (picks dataset updated 20:57 UTC)
- Downloaded fresh `manwithacat/vqcc-apache-public-picks` to `/tmp/picks_new` (1.0GB). Summary: 663 families,
  565 factorizations, 84 word tables, 1767 angle parts; best chemistry still T00 (`b7e3f98720cc`, rows1219, J5,
  brot7, 15 slots, 91 families) best family `3bff55d0c621` (dennis6886, 18:58) cost **244,110,051.091446**
  vs our submitted 92b cost 244,110,051.095787 (difference 0.0044 cost = 1.8e-11 relative; same displayed score).
- Best invsqrt still `6b4fea0d` Roman M cost 60,058.0240943 (36q); best DQI still `52c16613d889` Youich Wada
  cost 304,972,132,671.95 (900q, ranking basis zero-failure). No new public cost jump.
- Leaderboard snapshot 20:50: teams5251, 1st 36.97325, 10th 35.09971, 50th 34.13208, 100th 33.81293,
  silver rank262 score33.6538, bronze rank524 score33.64708. Our 33.64708 is exactly bronze cutoff; user target
  **34.16** would be near top50, **35.10** = top10, **36.0** ≈ top3-4; third-place snapshot 36.23979 (Dec19).

### 5.3 Negative-results ledger + cost-model facts (`manwithacat/vqcc-chemistry-negative-results`)
- Official chemistry cost = `lambda_eff * T_total * Q_total`; for current 92b: heuristic T=6422, angle L=3220/pass
  (T_angles=6440), heuristic Q components persistent83 temp287; angle persistent35 temp82 -> Q_total=105
  + 83 + max(287,82)? exact persistent=83+35=118, temporary=max(287,82)=287 -> Q=405.
- Certified rank bound (NR-0624): `rank <= R*min(B,C)`; LB(289)=20.187 mHa > gate; LB(290)=19.858 sharp;
  LB(300)=16.70, LB(310)=13.95, LB(384)=4.98. Therefore any feasible R*min(B,C) must be ≥290.
- Cost cliffs: one Q qubit = 0.247% cost (~16 Toffoli/pass); C45→44 heuristic T −81 (−0.63% total T), C45→40
  heuristic T −398 (−3.1% total T); C≤25 lowers temp to286/pers81 => Q_total 402 instead of405; but rank bound
  requires R*C≥290 so C≥33 for R9.
- J tradeoff with `cellsynth` exact static counts on 92b: J5 K15 total 4280, J4 K19 total5168 (+20.7%, Q−7 but
  cost worse), J3 K25 total5600 (+30.9%, worse); J6 exceeds 128-qubit cap in generic compiler.
- Shape pricing under published-rate loader scaling with exponent ~0.42–0.6 (ThemBones measured L drops only 4.5%
  for rows1219→1092): small-group high-R shapes with A=N+R*B≈900–1200 can save 20–30% heuristic T and 1–5% T
  total, estimated score 35–36+ **if fitted**; examples R20B45C19 A976 Q387 hT4108; R24B35C15 A916 Q387 hT3997;
  R18B63C20 A1210 Q387 hT4431; R22B46C18 A1088 Q387 hT4169. Must satisfy loader qubit cap; A≤1219 J5 brot7
  tensorqrom fits (rows916 default q107, rows1210 q125; A1462 fails q129 fallback), so A≤1219 is target band.
- Loader compilers analyzed: BLTC ThemBones on full1219 rows gives L=3612/pass (slot values [269,264,230,226,...]);
  on truncated1092 rows L=3449; cellsynth J5 L≈4280; public maoxin loader L=3220. Open compilers are above public,
  so new tables need either fewer rows/output bits or kernel-relation search; tensorqrom signed-gauge J5 builds
  ~247–264 cost/slot on random signed tables and fits qubit cap for rows≤1219.
- Public tooling discovered in `leotang09/vqcc-t7421-eligible-generators` (`msrc/`): T7421 owns full Lera/marculera
  pipeline: `fit.py` seed (pivoted Cholesky + kmeans + OMP), `lbfgs_fit.py`, `fastfit.py` (packed pair-space JAX
  optax L-BFGS), `quantize.py` (progressive signed-gauge brot-bit rounding, arbitrary shape), `refine.py` (column
  gauge + offset L-BFGS), `refit_weights.py` (exact numpy WeightProblem), `build.py --qrom tensor`, `fourqrom.py`,
  `qsearch.py`; plus `danishlynxthembones/...` loader engine and `manwithacat/vqcc-loader-workbench` IR tools.

### 5.4 Local experiments toward reusing public loaders without recompiling
- Tried dropping one column per rank orthogonally while preserving old h1p (per-rank `q ⊥ W_big[r]`) to get C44
  with same `angle_words`/loaders. Per-rank optimal drop reduced e2 from307 mHa to **21.35 mHa** while e1 stayed
  exactly old19.99999997 mHa and E_gap unchanged3.914898. However Lambda L1 blew from282→545; `rotate_columns`
  gauge sweeps/hops brought it to309.4 (lambda_eff49.06), still 4.7% worse; and optimizing W on the fixed-k
  manifold (`W w_b = k_old`) reduced e2 only 21.35→20.995 mHa after200 Adam steps with tiny lr; not feasible ≤20.
- Analysis: fixed old one-body words/h1p constrain h1p strongly; linear LS fit of old h1p in span of all1143 basis
  projectors leaves residual16.98 mHa (actual e1 19.82), so max e1 slack is only~0.2 mHa; C pruning without
  changing one-body words cannot restore e2/e1/Lambda. Dropping rank9 similarly increases h1p span residual to
  169.6 mHa. Therefore public-loader truncation cannot support reduced C/R/B; new table + loaders are required.
- DQI pair-cancellation notebook (`fhjzwh...`) statically removes142 conditional CCX from52c by a fixed binary
  rewrite (`digest 622830...`); at most142/316k=0.045% DQI mean, score gain ~0.005 points, not enough for
  silver/34.16; kept as minor fallback, not main path.

### 5.5 New GPU training line launched (JAX/optax T7421 pipeline)
- Probed Kaggle GPU environment: JAX0.11.1 + optax0.2.8 available on T4 x2; created private datasets
  `artorias12/vqcc-starter-all2` with starter kit `dfthc/`, `starter/`, `verifier/`, `data/`.
- First fit-test kernel (`vqcc-7421-fit-test`, shape R20 B45 C19, seed + `chem/fit.py --lbfgs 3000`):
  seed residual980.9 mHa, JAX GPU L-BFGS 3000 steps in~37s reduced epsilon_fro to **101.8 mHa** (still far from
  ~12 needed), float32 optax progress slowing. This confirms GPU iteration speed (~80–200 steps/s) and shows cold
  seed is poor / lbfgs schedule needs fast packed optimizer and longer campaign.
- Launched `artorias12/vqcc-fastfit-r20b45c19` (running 22:20 UTC): uses `msrc/fastfit.py` packed pair-space
  objective `error2(U,w)+2e-5*D(w)` with optax L-BFGS in jitted chunks (`chunk=100`), saves `fit_fast.npz` every
  2000 iters, target stop e2<12 mHa, max_seconds3600/max_iters120000. If continuous e2 reaches≤~13 mHa, next steps:
  `msrc/quantize.py --brot 7 --smart --kappa ...` -> `refine.py --brot7` -> `refit_weights.py --target19.9` ->
  `build.py --brot7 --qrom tensor` (or fourqrom/qsearch), verify official score, assemble with current
  invsqrt/DQI and submit if chemistry cost <244.11M.

## 6. Open issues / next decisions
- Monitor fastfit kernel; if R20B45C19 cannot reach low continuous e2, test a shape with larger B / rank
  (R22B46C18, R18B63C20 or R20B52C19) and/or float64 polish + Adam; cap kernel runtime to credits.
- Once a feasible new table exists, compile loaders with the cheapest open path (tensorqrom + qsearch/kernel_search
  or ThemBones engine) and verify Q_total/T_total/λ_eff; break-even target is current cost244,110,051.
- Keep fallback: public portfolio92b/DQI52c; NTT#60125107 pending; GGA fork ERROR (needs inspection/fix/submit).

## 7. Update 2026-12-19 23:35 UTC — warm-seed kits, loader-extension, shrink tests

### 7.1 Key new datasets and seeds found
Downloaded and evaluated public small-group seed kits:
- `daijizaiten/vqcc-warm-b63-kit` (`best_27x60x30` continuous e2=11.03 mHa, Lambda~1288 raw offsets;
  `best_27x60x28` 11.43, `best_27x60x26` 11.77, `best_27x60x24` 12.16, `best_27x60x22` 12.83,
  `best_27x60x20` 13.56, `best_27x60x18`14.58; `best_18x63x25`27.40; `best_16x63x28`32.98;
  `polished_l4_9x127x44`13.01; `polished_af_9x127x45`12.87; shapes A=76+R*B).
- `daijizaiten/vqcc-cs-seeds-kit`: compact seeds (mostly ~0.7–1.4 Ha continuous before fit), plus full
  marculera/lera `dfthc_refit` pipeline including `public_seed.py`, `compact_seed.py`, `shrink.py`,
  `middle.py`, `fastfit.py`, `quantize.py`, `refine.py`, `refit_weights.py`, `tensorqrom.py`, recipes.
- `nehathakuro/vqcc-b63-maxcos-kit` and `techtech69/vqcc-chem-ckpt3`: maxcos seeds (18x120x60 etc) and
  chemical checkpoints with rounded 7-bit results (e.g. 3x255x130 e2=742 mHa, far from feasible).

### 7.2 Loader row / qubit-cap analysis
- Verified public 1219-row loaders (15 circuits, J5, brot7) can also be simulated validly at A=1220 (one
  extra address) but fail by A≈1250 (`ANGLE_0: uncorrected phase kickback`). This allows shapes with
  A=1220 (R*B=1144, e.g. R22B52 or R8B143) to reuse public loaders, but regrouping old basis rows into new
  groups changes the group subspaces and target tensor has unrepresentable cross-group blocks (ALS on
  fixed U stalls at e2≈1.54 Ha), so old loader reuse does not give new small-B shapes.
- Tensorqrom signed-gauge J5 brot7 on random tables: rows916 default q107 cost247; rows1210 q125 cost264;
  rows1276 default q129 but low-group fallback q117 cost283 (fits); rows1462 fallback q129 (fails cap);
  rows1696 default q155/fallback143 (fails); J4/J3/J2 on1696 give fallback q137/131/125 with projected
  L per pass 5320/5875/7220 (too high vs allowed ~4034). So small-B shapes with A≈1200–1280 are usable
  with tensorqrom at ~264–283 cost/slot (~3960–4245 per pass), giving projected scores near34–34.2 for
  shapes like R18B60C26 A1156 (hT4956, Q389, score~34.16), R18B63C25 A1210 (hT4877, score~34.18),
  R22B52C20 A1220 (hT4803, score~34.24), **if continuous fit reaches ≈12–13 mHa and rounding survives**.
- Warm seeds at R27B60 (A1696) are excellent continuous fits (11.0–14.6 mHa) but loader cap fails for
  standard J5 tensors; nearest feasible shapes with same seed family (drop to R18–19 at B60) require
  eliminating9 groups.

### 7.3 Training / shrink experiments (all with JAX/T7421 pipeline on Kaggle T4)
- `vqcc-fastfit-r20b45c19` (cold seed + fastfit float32, kappa2e-5): stalled at e2≈61.9 mHa after84k.
- `vqcc-lbfgs-r18b63c20` (scipy L-BFGS-B via `msrc/lbfgs_fit.py`, float64): ~7 eval/s, e2 312→85.8 mHa at
  eval1600, would need far more compute; deleted.
- `vqcc-fastfit-r22b46c18` (cold seed, kappa0): e2 100→62.8 mHa at10k; same plateau, deleted.
- `vqcc-fastfit-r8b127c52` (cold seed, kappa0): reached e2=19.345 mHa after80k (888s) plateau; fastfit
  float32. Even this best-fit shape needs loader compilation; tensorqrom rows1092 cost ~? and shape
  hT6517 gives score~32.5, so not useful.
- `vqcc-cfit64-r8b127c52` (float64 cfit): only ~8 it/s on T4, e2 115.7 at iter500; stopped (too slow).
- `vqcc-shrink-r18b60c26`: starting from warm seed `best_27x60x30` (11.03 mHa), dropping groups27→18
  with middle.py (stages26..18, copies26, 800 fade/1200 stage_fit) raised e2 11→13.6 after copies,
  21→16.2 after first group drop, then to34–37 mHa by group19/18; small-group direct drops fail. Deleted.
- `vqcc-shrink-r27b42c20`: `shrink.py --merged --device --f32` from `best_27x60x30`, schedule
  `54x28,48x24,42x20`: fading to54x28 gave18.9→22.6 then fit20.34 mHa; next48x24 gave32.6→38.9 then
  fit32.89; next42x20 52.6 before deletion. Aggressive basis/copy fading loses too much; target
  R27B42C20 (hT4676,Q389, projected score34.3 with tensorqrom) not reachable with this schedule.

### 7.4 Current conclusion / next steps
- The remaining gap is **fitting small-B shapes** (R18–27, B42–63, rows≤~1220) to continuous e2≤~13 mHa
  with roundable 7-bit words, plus loader compiler efficiency. Warm seeds prove the R27B60 manifold can
  reach11 mHa, but they exceed loader qubit cap; feasible-row shapes at small B have not reached low
  error with our cold seeds, modest L-BFGS, group drops, or aggressive fades.
- Next options if credits remain: (a) run a much longer float64/Adam+QAT campaign from warm seed into a
  feasible shape with small B (e.g. R18B63C25/R18B60C26), including `compact_seed.py` + multi-stage
  L-BFGS as in Marculera README (requires public-quality seed + L-BFGS stages; T4 float64 is ~10x slower
  than A100), or (b) find/borrow a higher-performance loader compiler for A≤1280 tables, or (c) pursue
  narrow improvements in invsqrt/DQI/loaders; public frontier remains 33.64708.
- No new submission was made in this block; existing best 33.64708, 2 quantum daily slots untouched.

## 8. Update 2026-12-20 08:00 UTC — CPU-first attempt under submission gate
- Exact score formulas re-verified: invsqrt `Q*(meanToffoli+0.25*T)`, DQI `R*Q^2*T`, chemistry
  `lambda_eff*T*Q`; GM of ref/cost ratios. Local baseline GM33.64687568, public33.64708.
- Track A invsqrt: circuit 36q, 35,555 ops, 1,782 Toffoli-like; 31,551 parsed gates; all 36 wires
  overlap from gate ~263 into the 29k range (max simultaneous lifetime interval overlap36). Q35 ledger
  exhaustive negatives consulted; no Q35 candidate produced. Q35 would add +0.31744 score; need +5.3
  Toffoli-eq/shot additionally for34.0.
- Track B DQI: latest public control-screening report `VQCC_DQI300_report.json` had proposed 2 deletions
  rejected (`paired.ok=false`, mean_saved0), baseline kept. Fixed 142-CCX rewrite max0.045% DQI cost
  (~+0.005 score), below33.95 submission gate. DQI -10q lever +0.2495; old890q line still ~1.5% worse.
- Track C R8B127C46: exact heuristic Q404/T_heur6094/A1092; break-even loader T≤3199/pass for cost
  236.5M/score34.0. Open ThemBones rows1092 L=3449/pass => cost245.97M score33.562 (worse);
  tensorqrom estimated L=3858 =>score32.886. Aborted before GPU per rule; no GPU job spent.
- Result: no candidate >=33.95 local; 2 submission slots and GPU quota unused; bottleneck is new
  high-quality loader compiler for chemistry or new-width invsqrt encoding. Full table in
  root `EXPERIMENT_TRACE.md`.

## 2026-12-20 15:00 UTC — Reverse-engineering public quantum repos + current invsqrt audit
- Inspected workbench/Syed/Ahmed/ThemBones/public picks/negative ledger:
  * Loader family is transition-chain IR; previous words are free inputs (53-61% ANDs read them); workbench emits all 15
    maoxin loaders but 5 exceed 128q in prototype; redundancy/merge searches found no savings across403 families.
  * Syed generators: 43q invsqrt/890q DQI/4028-CCX chem; Ahmed J5 compiler layout128=11+40+77 (8-bit1366 rows);
    public picks best chem3bff cost244,110,051.091446 (tiny 0.0043 better than92b), invsqrt6b4 60,058.024, DQI52c 304.97B.
- Implemented current6b4 invsqrt all-input bit-packed C++ audit: 1,782 static Toffoli-like (1700 CCX/28 CCZ/54 CSWAP),
  1293 unconditional/489 conditional, mean active1431.31 vs official1431.89; 81 implied,28 rare CCX fire<=300.
- Tested 56 rare-gate edits (delete/CX from either control): 18 passed affected-input mini-check, 0/56 passed all-input
  functional restore/dirty check. No free invsqrt gate; matches public negative audit. No submission.
- Artifacts in `quantum_reverse/`; next plan Q35/rotation-overflow, chain-XAG compiler/co-design, DQI audit.

## 2026-12-20 15:08 UTC — Latest public picks update submitted (pending)
- Downloaded updated `manwithacat/vqcc-apache-public-picks` (version 61, 2026-12-20 14:11; 668 families):
  * invsqrt `25090d7b9d85` (Atakan Aldemir) cost 60,049.040911 vs previous 60,058.024094
  * DQI `480869d9e6ed` (Atakan Aldemir) zero-failure cost 304,980,703,516.56 vs previous 304,972,132,671.95
    (new pick has zero-failure/robust local status; old 52c had latent-failure note)
  * chemistry `8be771c31ca7` (varianceofx assignment refit) cost 244,110,047.132269 vs previous 244,110,051.0958
- Assembled 18-member zip from dataset via `vqcc_picks.write_submission`; projected local GM **33.6482383976**
  vs previous local GM 33.6468756807 (+0.00136).
- Submitted as ref **60171977**, description "public picks Dec20: invsqrt25090 dqi480869 chem8be771",
  status PENDING at 15:11 UTC. Previous best remains 33.64708 COMPLETE.
