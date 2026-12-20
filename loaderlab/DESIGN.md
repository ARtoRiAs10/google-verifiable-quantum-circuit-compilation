# loaderlab design notes (Phase 0/1)

## Verified baseline (92b table, A=1219, J=5, brot=7, 15 slots)
- Table SHA256: `fc5b8c...` (see BASELINE_REPORT.json); rows1219, outputs75, R9 B127.
- Official word metrics: `error_1=0.020000`, `error_2=0.020000`, Lambda≈282.43, E_gap≈3.9149,
  lambda_eff≈46.86214.
- Public slot0 loader anatomy (`angle_k_0.kmb`): 128 qubits, static Toffoli-like=244, 31?k parsed gates,
  HMR-based uncompute present; selection register11, five word registers of7 (35 word qubits, 82 workspace).
  Public family total L=3,220/pass.
- Open baselines on same table:
  - BLTC ThemBones: 3,612/pass (slot0=269; slot2=230).
  - ThemBones full kit `chem_loaders_compile.py` (effort2, lb4, blocks/groups): 3,682/pass
    (per-slot [269,269,235,231,235,269,235,269,235,231,234,269,236,231,234]).
  - cellsynth J5: 4,280/pass.
  - tensorqrom signed-gauge: ~247–264/slot on random tables; requires signed-gauge table.
  - Gauge search `chem_loaders_compile.py gauge` on 92b: no change (3682→3682, table already gauge-optimal
    for this engine).

## Cost target
For R8 B127 C46 (A=1092, heuristic T=6094, Q=404, λ≈46.862):
- score34.0 needs L ≤ 3,199/pass;
- score34.5 needs L ≤ 2,930/pass;
- public-proportional rate (~2.64/row) predicts L≈2,885 → score≈34.59.

## Compiler plan
1. Lift public loader family with `vqcc-loader-workbench/tools/loader_ir.py` (AND/cache truth tables,
   output GF(2) readout, measurement phase corrections) and verify with BLTC replay.
2. Parameterize public hub/spoke high-cache plan; replace its table-specific truth tables with target
   table deltas. For each slot solve cached product basis over GF(2) using relation search
   (`qwerty/src/kernel_search.py`) + beam/local search over cache selection and output ordering.
3. Emit via `bltc/emitter.py` or workbench `loader_emit.py`; enforce 128q; exact replay all addresses.
4. Validate chemistry with official verifier; assemble submission only if local score improves.

## Status
Phase 0 framework/tests complete (`loaderlab/`, 2 tests pass, one-command reproduction works).
Public-plan lift and original compiler passes are next; open baselines still miss break-even, so no
improved chemistry circuit/submission has been produced yet.

## Task 0 arithmetic (official verifier formula)
- Current 92b: Q=405, T_rest=6422, L=3220, T_total=6422+2*3220=12862,
  λ_eff=46.8621417278, S_chem=244,110,051.09578738.
- Overall baseline GM: 33.64687568069754.
- For target score St with invsqrt=60,058.0240943 and DQI=304,972,132,671.94635 fixed:
  S_chem_target = S_chem0 * (GM0/St)^3; T_total_max = S_chem_target/(λ*Q); L_max=(T_total_max-6422)/2.
- Target 34.0: S_chem≤236,582,785.6236; T_total≤12465.393; **L≤3021.697/pass** at Q405/Trest6422.
- Target 34.5: S_chem≤226,444,932.8609; T_total≤11931.236; **L≤2754.618/pass** at Q405/Trest6422.
- These match the user's ~3020/~2755. Earlier 3,199/2,930 numbers were for the planned R8 B127 C46 shape
  (Q404, heuristic T_rest=6094): L≤3201.12 (34.0) and≤2933.38 (34.5). Both are correct for their shape.
- T_rest=6422 breakdown from SpinFreeData_V1: outer_state_prep 335 + inner_state_prep 4137 +
  givens_rotations 1950. All are fixed heuristic-model costs for fixed R,B,C,brot; the submission controls
  only the 15 ANGLE circuits (2*L), not these heuristic components. Q_total=83 heuristic persistent +
  35 angle persistent + max(287 heuristic temp,82 angle temp)=405.

## Task 1 public slot0 truth-table anatomy (all 2048 addresses, bit-packed)
- Valid rows 0..1218 only; invalid 1219..2047 are don't-cares. Our simulation reproduces all 6095 valid
  word bits with 0 mismatches; invalid rows output arbitrary nonzero words (4097/4145 invalid bits nonzero).
- 244 CCX = **147 workspace ANDs** (targets q46..127, target before always0; one HMR per creation on same
  wire; 82 workspace slots reused; max live82; lifetimes in gate indices min618/median31630/max47962)
  + **97 word-output product ANDs** (targets word bits q11..45; only 10 direct target bits, mask fanout via
  CX touches avg17.19/35 output bits, range1..23; total1667 incidences; no word targets have zero support).
- All 147 workspace AND functions and 97 word products are linearly independent over GF(2) decoration;
  ANF degrees are high (workspace degree7-8 mostly, 19 degree2; word products degree9-11), so this is a
  general GF(2) multiplicative-complexity/XAG network, not a simple high/low monomial table.
- Controls: 488 CCX control sockets = 431 selection wires + 57 workspace wires + 0 word wires. Expressed
  over initial 11 selection bits + prior workspace products, controls have dense support avg37.8
  (workspace CCX) and62.3 (word CCX); average CX/CCX=37406/244=153.3.
- X gates: 13, all on word bits q15,22,23,25,26,29,30,34,35,37,40,41,42 (affine/template constants).
- Qubit cap: 11 selection +35 word +82 workspace =128 exact.
- Task-1 hypothesis verdict: confirmed qualitatively (82-slot rolling basis + dense XOR controls +
  HMR-uncomputed cached ANDs + multi-output product terms), refuted in counts (~80 basis /~170 products was
  actually 147 rolling workspace ANDs over 82 live slots +97 output products =244 total; product terms are
  97, not~170).
- Reproducibility stop point: exact circuit structure is recovered at gate/function/count level, but the
  public synthesis algorithm selecting the 147 cached functions, 97 output products, and control XORs is
  not a simple high/low-row split; it is a general GF(2) XAG/cache optimizer over dense ANF functions.
  A from-table generator reproducing 244 CCX was not built; this is where Task1 stops.

## Task 0 per-slot targets
- Current shape 92b: (3220 - 3021.697)/15 = **13.220 fewer CCX/slot** average for 34.0.
- Current shape 92b: (3220 - 2754.618)/15 = **31.025 fewer CCX/slot** average for 34.5.

## Task 1 headroom count (measured from slot0 circuit, GF(2)^1219)
- Effective dimension d_t = rank of currently live control-eligible wires (selection0..10 + workspace46..127)
  before each AND: all-AND min/median/avg/max = 11 / 92 / 78.148 / 93; workspace-AND avg 69.408;
  word-AND avg 91.392. Max live space=11 selection+82 workspace=93.
- HMR survival: 0/147 cleared workspace-wire values remain in span of remaining live eligible wires;
  all 147 HMRs genuinely discard one dimension (no embedded combos survive). 4/147 match last-ws function value.
- Parameter bits: sum 2*d_t = 38,136 control-choice bits; all 244 nodes have nonzero output fanout
  (35 bits/node = 8,540 possible fanout bits); baseline address/const affine terms 35*12=420 bits.
  Total free params **47,096** vs constraints 1219*35=**42,665** -> ratio **1.10386x**.
  Actual nonzero coefficients: 23,198 ctrl + 4,234 fanout + 204 baseline = 27,636 (0.648x).
- Perturbation tests on real circuit (exact quantized outputs):
  control coefficient flip avg changes 3,083.0/42,665 output bits (7.23%), 0/120 no-effect;
  fanout coeff flip avg 306.8/42,665 (0.72%); baseline affine bit flip avg 599.9/42,665 (1.41%).
- Verdict at user threshold (~<=1.1x): generic compiler cannot beat 244 by 5% on this table.
  Recorded; went straight to Task4 (no Task2/3 search).
- Public check: Daniel Osinor Momoh's public "VQCC headroom audit" (Dec 2026) independently reports
  chemistry frozen/KKT, algebraically irreducible loaders (whole-block deletion 0/3225, leaf drops 0/3225,
  swap search 0/215579), and "Prize left: 0" absent a fundamentally better XAG synthesizer. Daniel/Salim
  public XAG benchmark notes incumbent signature ~98 degree9-11 sign-flip products +~147 cached degree-2
  partial products; public don't-care gauge mask 2,329 table entries / 4,333 loader word slots. maoxin123's
  public 3,220-CCX notebook documents the current 244/239/238.. loader split and nullspace cascade.

## Task 4 error-budget-aware approximation
### 4a Official refit_weights objective exchange rate
Measured with the official `dfthc_refit/refit_weights.py` WeightProblem/objective (no refine rounds):
- target20.0 (baseline): e2=20.00000 mHa, lambda_eff=46.862142, Lambda=282.432231, E_gap=3.914898.
- target19.9: converged182 iters; e2=19.90213 mHa, lambda_eff=46.882703 (+0.0438%), Lambda=282.535331,
  E_gap=3.916908. Slope vs baseline: dlambda/de ~= -0.210 lambda/mHa.
- target19.5: L-BFGS hit maxiter500 before target; achieved e2=19.63527 mHa, lambda_eff=47.539163
  (+1.4446%), Lambda=285.172038, E_gap=3.990390. Slope 19.9->19.635: -2.455 lambda/mHa.
- target19.0: hit maxiter500; achieved e2=19.59394 mHa, lambda_eff=48.095213 (+2.6314%),
  Lambda=286.899128, E_gap=4.060022. Slope 19.635->19.594: -13.46 lambda/mHa.
  (Objective plateaued; targets 19.5/19.0 not reached by 500 L-BFGS iters. Near-20 slope is convex:
  buying ~0.1 mHa e2 slack costs ~0.044% lambda; buying ~0.36 mHa costs ~1.44% lambda.)

### 4b Exact single-entry sensitivity (exact quantized formulas, sampled 60 two-body +20 one-body
### entries per bit plane; formula validated to 1e-16 e1/e2 on direct official flip)
Per bit (two-body flips, delta mHa; median/mean):
- bit0: active53/60; |de1| med0.116 mean2.123; |de2| med0.00178 mean0.292 max12.53; 11.7% zero effect,
  1.7% beneficial. One-body |de1| med0.00789 mean2.338 max37.9.
- bit1: active59/60; |de1| med0.580 mean8.244; |de2| med0.0158 mean0.584 max13.32;
  one-body |de1| med0.151 mean2.401 max32.9.
- bit2: active55/60; |de1| med0.523 mean14.389; |de2| med0.0176 mean1.381 max33.19;
  one-body |de1| med0.293 mean1.754 max17.6.
- bit3: active58/60; |de1| med1.805 mean46.690; |de2| med0.0835 mean5.669 max164.26;
  one-body |de1| med3.080 mean8.619 max54.9.
- bit4: active58/60; |de1| med8.525 mean91.589; |de2| med0.3358 mean11.682 max180.94;
  one-body |de1| med10.028 mean24.940 max191.28.
- bit5: active59/60; |de1| med15.384 mean148.522; |de2| med0.8535 mean25.516 max679.79;
  one-body |de1| med12.097 mean57.378 max252.37.
Heavy-tailed: baseline sits at constraint boundary (e1=e2=19.99999997 mHa, E_gap=floor+1.7e-11), so almost
every single-bit flip raises error (mostly de2>0; only rare bit0/1 decreases).

### 4c/4d Approximate synthesis go/no-go
No approximate XAG/synthesis engine built (Task1 threshold stopped exact; public audit reports 0 savings
from mask-relaxed deletion/leaf/swap searches). Measured best DeltaL=0. Go/no-go formula
(1-2*DeltaL/T_total)*(1+DeltaLambda/Lambda) <=0.969 is **1.000 >0.969: FAIL**. Even with measured refit
points, required chemical loader saving is:
- e2=19.902 (lambda +0.044%): need DeltaL >= 202.1/pass (factor T<=0.96858);
- e2=19.635 (lambda +1.445%): need DeltaL >= 288.2/pass (factor T<=0.95519);
- e2=19.594 (lambda +2.631%): need DeltaL >= 359.1/pass (factor T<=0.94416).
No such savings demonstrated; stopping.
