# XAG Loader Compiler — Software Requirements & Research Plan

**Working name:** `xaglab` / `moxag`
**Purpose:** Build a standalone, architecture-aware XOR-AND graph (XAG) compiler for 7-bit chemistry angle-loaders in the Kaggle `google-verifiable-quantum-circuit-compilation` competition, with the goal of reducing chemistry loader CCX cost and/or enabling lower-cost chemistry table shapes.

**Primary target:** Beat the current verified portfolio local score `33.64687568` (public `33.64708`) with a verified margin, ideally reaching `>=34.0`.
**Hard rule:** No candidate/submission counts unless it passes exact replay, official verifier on fresh seeds, does not increase `Q_total`, and lowers `L`.

---

## 1. Exact problem statement

### 1.1 Submission object and contract

A `dfthcsos` submission consists of:

- `J = 5` angle-word registers, each `brot = 7` bits wide (`35` word qubits total).
- `selection` register with `ceil(log2(A))` qubits, where `A = 76 + R*B` rows.
- For the current public 92b chemistry table:
  - `R=9, B=127, C=45, brot=7, A=1219`
  - `selection` width = `11`
  - `word_0..word_4` width = `7` each (`35` qubits)
  - maximum total circuit width = `128` qubits
  - workspace budget = `128 - 11 - 35 = 82` qubits.
- Each `ANGLE_k` circuit implements the reversible XOR oracle:

```text
ANGLE_k : |a>|z> -> |a>|z XOR delta[k,a]>

delta[0,a] = batch[0,a]
delta[k,a] = batch[k,a] XOR batch[k-1,a],  k >= 1
```

where `a` is the address and each `batch[k,a]` contains `J=5` words (`35` bits).

All workspace qubits must start and end in `|0>`. Selection must be unchanged. `HMR` measurement outcomes are random/seeded; measurement-based uncomputation must leave zero phase using conditioned `Z/CZ/CCZ/NEG` fixups. `Z_POW` is forbidden.

Charged gates: `CCX`, `CCZ`, `CSWAP` (conditioned forms charged only when the condition bit is set).
Free gates: `X`, `CX`, `CZ`, `Z`, `HMR`, `NEG`, conditioned diagonal gates.

Official gates:
- `error_1 <= 0.020 Ha` (`20 mHa`)
- `error_2 <= 0.020 Ha` (`20 mHa`)
- `Lambda > 49.0`
- `E_gap > 3.914898 Ha`
- `gap_in_domain`
- max circuit width `<= 128` qubits
- exact replay/load consistency across all valid addresses and reverse pass.

### 1.2 Scoring formula

```text
lambda_eff = sqrt(E_gap * (2*Lambda - E_gap))
T_total    = T_angles + T_rest
Q_total    = persistent_heuristic + J*brot + max(outer_temp, inner_temp, angle_temp)
score      = lambda_eff * T_total * Q_total
```

Current 92b baseline:
- `Q_total = 405`
- `T_rest = 6422` = `outer_state_prep 335 + inner_state_prep 4137 + givens 1950`
- `T_angles = 2*L = 6440` with `L = 3220 CCX/pass`
- `T_total = 12862`
- `lambda_eff = 46.8621417278`
- `S_chem = 244,110,051.09578738`
- `error_1 = error_2 = 19.99999997 mHa`
- `Lambda = 282.4322311394`
- `E_gap = 3.914898000039`

### 1.3 Required loader cost targets

Current shape (`Q=405`, `T_rest=6422`):
- `34.0`: `L <= 3021.697/pass`
  - average reduction: `(3220 - 3021.697)/15 = 13.220 fewer CCX/slot`
- `34.5`: `L <= 2754.618/pass`
  - average reduction: `31.025 fewer CCX/slot`

R8 B127 C46 planned shape (`A=1092`, `Q=404`, `T_rest=6094`):
- `34.0`: `L <= 3201.124/pass`
- `34.5`: `L <= 2933.385/pass`
- public-proportional rate (~`2.64 CCX/row`) predicts `L~2885` -> score ~`34.59`.

Score sensitivity:
- 1 total CCX/pass saved across all 15 slots: `~+0.00174` GM.
- Current 92b baseline per-slot CCX:
  `[244, 239, 205, 200, 205, 239, 205, 239, 205, 199, 199, 238, 205, 199, 199]` = `3220`.

### 1.4 Public 92b slot0 anatomy (must be reproducible by the software)

Recovered from `/tmp/qcc_newout/cur_extract/dfthcsos/angle_k_0.kmb` over all `2^11` addresses:

- `244 CCX` total:
  - **147 workspace ANDs**: targets q46..127, target clean before AND; all 147 uncomputed by `HMR` (one HMR per creation, 82 workspace slots reused, max live = 82).
  - **97 output-product ANDs**: targets word bits q11..45; products fan out via free CX into average `17.19/35` output bits (range 1..23).
- Other public slot0 op counts: `CX 37406`, `CZ 6829`, `Z 3482`, `HMR 147`, `X 13`.
- Valid rows `0..1218`; rows `1219..2047` are don't-cares. Simulation gives 0/6095 valid output-bit mismatches.
- Live control-space dimension `d_t` over valid GF(2)^1219:
  - min/median/avg/max = `11 / 92 / 78.148 / 93`
  - max `93 = 11 selection + 82 workspace`.
- `HMR` survival check: `0/147` cleared values remain in span of remaining live eligible wires; each HMR genuinely discards one dimension.
- Parameter/constraint estimate:
  - control choices `sum(2*d_t) = 38136`
  - all 244 nodes have output fanout -> `244*35 = 8540` possible fanout bits
  - baseline address/const affine bits `35*12 = 420`
  - total `47,096` free bits vs `1219*35 = 42,665` constraints -> ratio `1.10386x`.
- Public notebook description matches this: incumbent loaders are chains of ~98 high-degree sign-flip products plus ~147 cached degree-2 partial products; adjacent products differ by one literal sign so each chain step costs one `CCX` via X-conjugation; second half of AND pairs removed by HMR uncompute.
- Public don't-care/gauge mask: `2,329` table entries / `4,333` loader-level word slots are free under the metric (values do not change decoded vectors).

### 1.5 Hard stop/negative constraints

- Do not repeat already-failed chemistry paths:
  - cold-seed late STE ramps,
  - multi-group drops, shrink/fade experiments,
  - reusing public loaders for regrouped tables,
  - dropping columns while keeping old one-body words fixed,
  - aggressive rank/group removal without retraining.
- Do not permute table rows unless the official contract for that table permits it; row order is the address mapping.
- Do not use approximation unless the measured net chemistry cost reduction clears the go/no-go:
  `(1 - 2*DeltaL/T_total)*(1 + DeltaLambda/Lambda) <= 0.969`.
- Do not submit “to test.” Submission gate: exact replay + fresh-seed official verifier + local score > `33.6469` with margin.

---

## 2. Required software architecture

The software must be a **library + CLI** usable independently of the competition notebooks. It should be installable as a Python package (with a compiled C++/Rust core) and expose a clean IR plus verification harness.

### 2.1 Package layout

```text
xaglab/
  __init__.py
  truth.py          # bit-packed GF(2) truth tables, care masks, ANF/Mobius/Walsh
  gf2.py            # incremental Gaussian elimination, rank, solve, nullspace
  xag.py            # multi-output XAG IR, node DAG, fanout, liveness metadata
  synth/
    exact.py        # SAT/SMT small-block exact synthesis
    sat_encoder.py  # Tseitin XOR/AND + cardinality + don't-care clauses
    signflip.py     # sign-flip chain / cached-partial architecture extractor
    lns.py          # large-neighborhood search + tabu/anneal
    delete.py       # node/product deletion, control re-solve, D tracking
    schedule.py     # live-window, HMR uncompute, register scheduling
    phase.py        # phase-correction synthesis and validation
  emit/
    kickmix.py      # .kmb/.kmx emitter, register layout, HMR/CZ/Z fixups
  verify/
    replay.py       # exact replay over all valid addresses
    official.py     # wrapper around official verifier / fresh seeds
    cost.py         # L/T/Q/lambda_eff/score formulas
  codecope/
    gauge.py        # don't-care/gauge/sign/offset/helper-bit search
    table.py        # table regeneration, rounding, shape co-design
    refit.py        # official refit_weights integration
  bench/
    benchmark.py    # public XAG table, official verifier, scoreboard
  cpp/
    gf2_core.cpp    # bit-packed GF(2) and LNS hot loop
```

### 2.2 Functional requirements by module

#### `truth.py`
- Represent Boolean functions on valid rows as packed bitsets (`uint64_t` arrays) with length `ceil(A/64)`.
- Support `A=1219` (current), `A=1092` (R8 shape), general `A=76+R*B`.
- Support care/don't-care mask per row/bit.
- Provide:
  - truth-table evaluation from ANF,
  - Möbius/ANF conversion,
  - Walsh-Hadamard/sign transform,
  - Hamming distance, rank inputs.

#### `gf2.py`
- Exact rank, solve `B x = y`, nullspace, and incremental row/column updates over GF(2).
- Must handle matrices of size `~1219 x ~250–500` efficiently in C++.
- Must provide exact `D` deficit calculation:

```text
D = rank([B; P; T]) - rank([B; P])
```

where `B` is available affine/control basis, `P` is product functions, `T` is target 35 output functions (with care mask).
- `D=0` must mean the targets are representable by affine combinations of the current basis/products.

#### `xag.py`
- Ordered AND nodes:
  - node `k`: `A_k & B_k`,
  - `A_k`, `B_k` are affine combinations over address bits `x_0..x_{m-1}`, constant `1`, and earlier node outputs,
  - node type: workspace/stored or streamed/output,
  - target qubit/register,
  - creation/deletion (HMR) lifetime,
  - fanout mask over 35 output bits.
- Outputs:
  - each word bit is an affine combination of address bits, constant, and node outputs,
  - support extraction of fanout and baseline affine terms.
- Liveness metadata and qubit schedule:
  - selection `m_sel`, word `J*brot`, workspace `Wmax = 128 - m_sel - J*brot`,
  - max live stored nodes `<= Wmax` (82 for current shape).
- Must support round-trip extraction of public circuits into this IR.

#### `emit/kickmix.py`
- Emit valid kickmix `.kmb`/`.kmx` with:
  - named `selection`, `word_0..word_{J-1}` registers,
  - workspace qubits within 128 cap,
  - `X/CX/CCX/CZ/Z/HMR` scheduling,
  - correct HMR conditional phase fixups,
  - no `Z_POW`, no illegal gates,
  - deterministic qubit ordering and register definitions.
- Must be able to reproduce public slot0 from extracted IR with exactly `244 CCX`, then all 15 public slots with total `3220`.

#### `verify/replay.py`
- Implement exact truth-table replay over all valid addresses and reverse pass.
- Check:
  - selection unchanged,
  - workspace final 0,
  - word values equal target deltas/batches on all valid rows,
  - reverse traversal clears words,
  - padding words zero,
  - phase check on random seeded HMR outcomes,
  - circuit width `<=128`,
  - charged gate count.

#### `verify/official.py`
- Wrapper around official `/tmp/qcc_comp/verifiers/dfthcsos/verify.py`.
- Run with fresh seeds, `SHOTS_PER_ADDRESS=64` (or official fresh verification), and report:
  - `error_1`, `error_2`, `Lambda`, `E_gap`, `lambda_eff`, `T_total`, `Q_total`, score, per-slot `L`.
- Must record candidate provenance and avoid submission before local score gate.

---

## 3. Core algorithms required

### 3.1 Mission 1 — Public architecture lifting and parameterization

1. Lift every public slot (`0..14`) into `xag.py` IR:
   - ordered AND nodes,
   - controls as affine masks over address/earlier nodes,
   - fanout masks,
   - HMR lifetimes,
   - phase fixup relations,
   - don't-care mask over valid rows.
2. Verify IR roundtrip emits `244` CCX for slot0 and `3220` total across 15 slots.
3. Identify the **sign-flip chain** construction:
   - parameterize output products `P_i` as a sequence where adjacent products differ by one literal sign/X-conjugation,
   - parameterize cached partial products `C_j` as ANDs of two affine forms/compositions,
   - separate what is table-specific from what is generator logic.
4. Produce a **table-general generator** `signflip.py` that accepts a new table `F(x)` and outputs an XAG schedule, not just replaying stored masks.

### 3.2 Mission 2 — Exact multi-output XAG synthesis with don't-cares

For a target table `F` and care mask `M`:

- Goal: minimize charged `CCX` nodes subject to:
  - 128-qubit cap,
  - live-window cap `Wmax`,
  - HMR uncompute and phase correctness,
  - exact outputs on all cared entries; don't-care entries may be anything.
- Required search layers:
  1. **Small-block exact SAT/SMT**:
     - input block size small (variables/subfunctions),
     - Tseitin encode XOR and AND nodes,
     - encode care mask: `F_out = T_out` only on cared rows,
     - cardinality/at-most-k AND constraints,
     - use CaDiCaL/Z3/Mockturtle/Percy-style exact synthesis for blocks.
  2. **Algebraic decompositions**:
     - ANF/ESOP sparse cover,
     - Ashenhurst-Curtis / XOR functional decomposition,
     - multi-output rank decomposition over GF(2),
     - tensor/CP decomposition for rank-1 product terms.
  3. **Output-stage linear solving**:
     - For fixed product functions `P`, solve exactly for fanout matrix and baseline affine coefficients so outputs match `F` on cared rows.
     - If unsolvable, compute `D` and use it as objective.
  4. **Workspace/cache selection**:
     - choose shared partial products maximizing reuse across output products,
     - respect live-window 82 and HMR schedule.
  5. **No generic 35-output/1219-row monolithic SAT**:
     - use decomposition + LNS; monolithic generic ESOP covers are known to blow up (public benchmark: 1004–2518 ANDs vs incumbent 245).

### 3.3 Mission 3 — Deficit-driven large-neighborhood search (LNS)

Implement the hot loop in C++/Rust with bit-packed GF(2) Gaussian elimination.

State: available basis `B`, product list `P`, target outputs `T`, care mask `M`.
Objective: minimize `(N_AND, D)` lexicographically, then live-window violations.

Required move classes:

1. **Output-product deletion/replacement**
   - delete one output product -> `N=243`,
   - anneal control-mask bit flips of remaining products,
   - after each move re-solve exact fanout matrix by linear algebra,
   - objective `D`;
   - track best `D` at `N=243, 242, ...`.
2. **Workspace node deletion/replacement**
   - start from latest-created nodes with fewest dependents,
   - delete/replace one stored node,
   - anneal controls of affected downstream nodes,
   - recompute downstream functions,
   - enforce live-window `<=82`.
3. **Search control**
   - multiple restarts, tabu list, both CPU cores; log trajectories.
   - stop/report rule: if after a serious CPU budget (`~20 CPU-hours` on slot0) `D > 0` at `N=243`, record floor.
4. **Don't-care-aware search**
   - evaluate `D` only on cared entries; allow arbitrary error on don't-care/gauge entries.
   - candidate only counts if `D=0`, `N<244`, live-window OK, emitted circuit passes exact replay and official verifier.

### 3.4 Mission 4 — Liveness, HMR uncompute, and phase fixups

For any synthesized XAG schedule:

- Track every stored node lifetime from creation to HMR uncompute.
- Ensure at most `82` live workspace nodes for current contract (or computed `Wmax` for other shapes).
- Every HMR-cleared AND must have a valid phase-correction sequence:
  - conditioned `Z`, `CZ`, `CCZ`, or `NEG` using measurement bits / known controls,
  - no residual phase on any sampled branch,
  - validate with seeded truth/phase simulator and official verifier.
- Free CX/X conjugation can be used to literal-flip controls and fan out products; emitter must optimize schedule without changing charged count.

### 3.5 Mission 5 — Table / shape co-design

The compiler must be able to co-design the chemistry table under the official contract:

- Search legal table freedoms:
  - don't-care/gauge entries (`2,329` entries / `4,333` loader slots on public table),
  - column sign gauge, offsets, helper-bit choices if they preserve official metric,
  - signed-gauge/±LSB rounding and word choices,
  - batch split / `J` / `brot`,
  - rank/shape `(R,B,C)` with retrained factorization.
- For any table candidate:
  1. synthesize loader family with `xaglab`,
  2. evaluate `L`, `Q`, `T_total`,
  3. run official `refit_weights` if weights are free,
  4. check `error_1`, `error_2`, `Lambda`, `E_gap`.
- Shape target:
  - `R8 B127 C46` (`A=1092`) reduces `T_rest` and `Q`; if loader compiler reaches public-proportional rate, projected `~34.59`.
  - Need chemistry fit `error_1,error_2<=20 mHa`, `Lambda>49`, `E_gap>3.914898`.
- Approximation gate is strict:
  - do not pursue approximate table errors unless measured net chemistry cost reduction:
    `(1 - 2*DeltaL/T_total)*(1 + DeltaLambda/Lambda) <= 0.969`.
  - Current measured refit exchange near 20 mHa is expensive: ~0.1 mHa e2 slack costs ~0.044% `lambda_eff`; ~0.36 mHa costs ~1.44%.
  - Baseline has effectively zero error slack (`19.99999997 mHa`), so approximation only pays with hundreds of saved CCX/pass.

---

## 4. Required validation and benchmark rules

Every synthesized candidate must pass in this order:

1. **IR checks**
   - controls only reference address/earlier nodes,
   - output affine system exact on cared rows,
   - live-window `<=Wmax`,
   - no forbidden gates/registers.
2. **Exact replay**
   - all valid addresses,
   - forward + reverse,
   - selection unchanged,
   - workspace clean,
   - words match target table on cared rows,
   - padding words zero,
   - phase check on fresh seeded HMR outcomes.
3. **Official verifier**
   - full fresh-seed run,
   - `error_1/error_2 <= 20 mHa`, `Lambda>49`, `E_gap>3.914898`, width<=128,
   - report `L`, `T_total`, `Q_total`, `lambda_eff`, score.
4. **Portfolio gate**
   - `Q_total` not higher,
   - `L` lower than portfolio baseline,
   - local score beats current `33.64687568` (public `33.64708`), with safe rounding margin (current internal gate `>=33.95` for a chemistry-only candidate).
5. **No submission without verified local score gain.**

Benchmark outputs must log:
- per-slot CCX before/after,
- total family `L`,
- `D` trajectories at `N=244,243,242,...`,
- max live nodes and qubit count,
- `error_1/error_2/Lambda/E_gap/lambda_eff/T_total/Q_total/score`,
- timings, seed, circuit hashes, negative results ledger.

---

## 5. Milestones / go-no-go

| Milestone | Requirement | Pass criterion |
|---|---|---|
| M0 | Public slot0 IR roundtrip | emit `244 CCX`, exact replay, official verifier PASS |
| M1 | All 15 public slots IR roundtrip | emit total `3220 CCX`, pass replay/verifier |
| M2 | Exact local search at `N=243` slot0 | reach `D=0`, live<=82, emit, replay+official PASS |
| M3 | General compiler on public table | produce family `<3220` with safe verifier PASS |
| M4 | New shape `R8 B127 C46` table | chemistry fit passes gates and official verifier |
| M5 | Combined candidate | local score `>=34.0` with margin (or strictly >`33.6469` first) |

Stopping rules:
- If Task-1-style parameter/constraint ratio is `~<=1.1x` and perturbation tests show no zero-effect/redundant controls, do not spend weeks on generic local search; shift to architecture extraction/co-design and other tasks.
- If after substantial search `D>0` at `N=243`, document floor and escalate to new architecture or invsqrt path.

---

## 6. Research papers / methods to build the core logic

The point of the literature is not to use a generic tool wholesale; generic ESOP/XAG covers already fail badly on this table. Use these methods to build a **specialized XAG + quantum-oracle compiler**.

### 6.1 XOR-AND / multiplicative complexity / exact synthesis

1. **Boyar & Peralta, “A New Combinational Logic Minimization Technique with Applications to Cryptology”** and **Boyar, Matthews, Peralta, “Logic Minimization Techniques with Applications to Cryptology”**.
   - Use: heuristic XOR-AND network minimization; basis for low-multiplicative-complexity circuits and shared intermediate products.
2. **Haaswijk, Soeken, Amaru, De Micheli, “SAT-Based Exact Synthesis: Encodings, Topology Families, and Parallelism”**.
   - Use: SAT encodings/cardinality constraints for exact synthesis of small subcircuits; parallel portfolio of exact solvers.
3. **Kojevnikov, Kulikov, Yaroslavtsev, “Finding Efficient Circuits Using SAT-Solvers”**.
   - Use: SAT-based exact circuit minimization with bounded AND count; adapt to multi-output care-mask blocks.
4. **Mockturtle (EPFL) / ABC / Percy-style exact synthesis libraries**.
   - Use: XAG/AIG/MIG data structures, cut rewriting, exact synthesis backends; do not use as final emitter without HMR/liveness constraints.
5. **ESOP minimization literature (EXORCISM-4 / multi-output ESOP minimization, Mishchenko & Perkowski)**.
   - Use: initial sparse ANF/ESOP candidate covers and don't-care-aware cover generation.
6. **Ashenhurst–Curtis / Boolean functional decomposition / XOR decomposition papers**.
   - Use: partition 35-output/1219-row functions into smaller blocks for exact SAT and high-sharing subgraphs.
7. **Tensor rank / bilinear complexity / GF(2) CP decomposition (Strassen 1969; Brockett–Dobkin 1978 and modern tensor-decomposition work)**.
   - Use: formulate rank-1 product terms `u_k(a) & v_k(a)` and fanout vectors over outputs; search low-rank multi-output decompositions with don't-cares.

### 6.2 Quantum oracle / QROM / state-preparation compilation

8. **Babbush et al., “Encoding Electronic Spectra in Quantum Circuits with Linear T Complexity”**.
   - Use: QROM/unary-iteration oracle architecture; compare unary iteration vs XAG/cached-product loaders; T-count accounting.
9. **Low, Kliuchnikov, Wiebe, “Trading T Gates for Dirty Qubits in State Preparation and Unitary Synthesis”**.
   - Use: ancilla/space tradeoffs, QROM/SelectSwap baselines, dirty-qubit reuse; conceptual basis for liveness/ancilla cap.
10. **Berry, Gidney, Motta, McClean, Babbush, “Qubitization of Arbitrary Basis Quantum Chemistry Leveraging Sparsity and Low Rank Factorization”**.
   - Use: chemistry oracle/QROM compilation context and R/B/C factorization tradeoffs.
11. **Gidney, temporary logical AND / measurement-based uncompute / windowed arithmetic papers**.
   - Use: HMR-based AND uncompute and phase-correction design; temporary AND gadgets allow uncomputation without a second CCX.
12. **Barenco et al., “Elementary Gates for Quantum Computation”** and reversible-logic-synthesis papers (Soeken/Meuli et al.).
   - Use: reversible oracle decomposition, Toffoli/relative-phase constructions, reversible synthesis with ancilla constraints.
13. **Quantum circuit uncomputation / reversible pebbling / time-space tradeoff literature (Bennett 1989 and descendants)**.
   - Use: compute/uncompute lifetime scheduling, live-window minimization, HMR cleanup ordering, maximum cached-node utilization.
14. **SelectSwap / tensor-QROM / signed-gauge QROM compiler papers and implementations**.
   - Use: alternative loader data encodings and address-splitting/gauge tricks; compare against XAG architecture under the same 128-qubit/35-word contract.

### 6.3 Accuracy-aware / co-design and circuit optimization

15. **Accuracy-aware quantum compilation / symbolic resource estimation papers (e.g. Meuli, Soeken, Roetteler, De Micheli-style work)**.
   - Use: co-optimize numerical word table (`brot`, rounding, don't-cares) against circuit cost; connect error metrics to resource cost.
16. **ZX-calculus / phase-polynomial / Clifford optimization papers (e.g. PyZX, Kissinger–van de Wetering)**.
   - Use: simplify free Clifford/X/CZ/CX parts, verify phase equivalence, potentially extract better HMR fixups; unlikely to change CCX count directly but useful emitter validation.
17. **Givens/DF-THC quantization and refit literature in the public competition lineage**.
   - Use: official `refit_weights`/one-body regeneration loop; spend error budget only when net chemistry cost improves.

---

## 7. Deliverable summary

A successful `xaglab` project should deliver:

1. A standalone Python+C++ package implementing the IR, solvers, emitter, replay, and official verifier wrapper.
2. Full extraction/reproduction of the public chemistry loader family (`244` slot0 / `3220` total) from the table/IR.
3. A table-general sign-flip-chain / XAG generator that can be run on new chemistry shapes.
4. A don't-care-aware LNS/exact synthesis loop with logged `D` trajectories and liveness/HMR validation.
5. Co-design support for table gauge/shape/refit, with strict official-verifier gates.
6. A reproducible benchmark report showing per-slot and total CCX before/after, score, and all negative results.

**Realistic expectation:** the existing public 92b table appears at its within-architecture floor. The best chance of material score improvement is not local deletion on slot0, but:

- recovering/generalizing the sign-flip-chain generator,
- applying it to a co-designed cheaper chemistry shape (e.g. `R8 B127 C46`), and/or
- building a genuinely better resource-constrained XAG synthesizer with don't-cares and exact small-block SAT/LNS.

If the compiler cannot reduce the family cost enough to clear the required go/no-go, stop and document the floor rather than spending submission slots.
