# loaderlab — CPU-only chemistry angle-loader compiler lab

Status: Phase 0/1 framework and exact baseline reproduction. The open compilers currently reproduced here
still exceed the public 3,220 Toffoli/pass frontier; this repository is the working harness for the
original compiler implementation (Phases 2–4).

## What is implemented
- `loaderlab/core.py`: load `angle_words` tables, SHA-256 provenance, per-slot batching (J=5, brot=7),
  compute exact official chemistry resources from a factorisation NPZ, and wrap the available open
  loaders/builders.
- `loaderlab/replay.py`: exact loader-family replay through the official `dfthcsos` circuit recovery
  path (`recover_words_from_circuits`, all addresses, both passes, exact scratch/phase checks).
- `loaderlab/analyze.py`: public `.kmb` loader anatomy: qubits, static Toffoli-like count, op histogram,
  parsed gate count, address/word registers, qubit lifetime intervals.
- `loaderlab/pipeline.py`: assemble/verify a submission directory with the existing invsqrt/DQI and
  chemistry members.
- `scripts/reproduce_baselines.py`: one-command Phase-0 baseline report.

## One-command reproduction (CPU)
```sh
PYTHONPATH=/tmp/qcc_out/kickmix_engine:/tmp/qcc_comp/verifiers .venv/bin/python loaderlab/scripts/reproduce_baselines.py \
  --table /tmp/qcc_newout/picks92/factorizations/92b0162b6037.npz
```
Environment paths can be overridden with `KICKMIX_ENGINE`, `VERIFIER_ROOT`, `BLTC_PY`, `THEMBONES_TOOLS`.

## Tests
```sh
PYTHONPATH=/tmp/qcc_out/kickmix_engine:/tmp/qcc_comp/verifiers .venv/bin/python loaderlab/tests/test_loaderlab.py
```

## Current measured baseline (real 92b table, rows=1219)
| compiler | Toffoli/pass | notes |
|---|---:|---|
| public maoxin 7-bit family | 3,220 | reference frontier |
| BLTC ThemBones | 3,612 | BLTC vendored engine |
| ThemBones kit `chem_loaders_compile` blocks/groups | 3,682 | full kit, effort2, lb4 |
| cellsynth J5 | 4,280 | generic cell model |
| tensorqrom signed gauge (rows1210 random) | ~3,960 projected | signed gauge required |
Target: ≤3,199/pass at A=1092 for score34.0; ≤2,930/pass for34.5.

## Next compiler phases
1. Lift the public loader family with `vqcc-loader-workbench/tools/loader_ir.py` and recover the hub/spoke
   special-column cache plan.
2. Add a relation/product search pass (GF(2) kernel search + beam/anneal) and canonical emitter via
   `bltc.emitter` / `loader_emit`.
3. Validate every candidate with `replay` and the official verifier before scoring.
