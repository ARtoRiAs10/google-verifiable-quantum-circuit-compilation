# Quantum competition reverse-engineering notes (current data)

## Traced public repos/artifacts
- `/tmp/manwithacat_vqcc-loader-workbench`: loader family IR/emitter; loader family is a transition chain
  (previous word bits are free inputs; 53-61% of ANDs read them). `loader_ir.py` lifts all 15 loaders;
  `loader_emit.py` rebuilds all 15 maoxin loaders, but 5 heaviest exceed 128q in prototype. `loader_corpus`,
  `loader_redundancy`, `loader_merge_scan` found no redundant AND/merge across 403 families.
- `/tmp/syed_gen`: full generators for 43q invsqrt, 890q DQI, 4,028-CCX 8-bit chemistry; chem rebuild byte-exact;
  invsqrt_generator has deferred phase/fusion search; dqi_generator has paired converter/deferred bulk.
- `/tmp/ahmed9`: J5 native compiler layout 128q = 11 selection + 40 word (8-bit) + 77 high cache, bit7
  sign-gauge scratch, three low-cache phases, relation plan; currently for 8-bit/1366-row tables.
- `/tmp/danishlynxthembones_vqcc-thembones-milestone-generators`: invsqrt source rewrites/deferred phases,
  DQI frontier scripts, chemistry BLTC compiler.
- `/tmp/picks_new`: snapshot 663 families / 84 word tables / 1,767 angle parts; best invsqrt `6b4fea0d`
  cost 60,058.024; best DQI `52c16613` 304,972,132,671.95; best chemistry `3bff55d0c621`
  cost 244,110,051.091446 (compared with our submitted 92b cost 244,110,051.095787).
- `/tmp/qcc_neg/ledger.csv`: 662 rows (321 kill, 43 partial, 11 observation, only 2 open idea: NR-0117
  narrower 7/6-bit words, NR-0166 AlphaTensor-style tensor decomposition). Public audit reports chemistry
  loader floor and invsqrt rare/dead gate trials negative on the public archive.

## Implemented audit on current invsqrt `6b4fea0d`
- C++ bit-packed simulation over all 3,133,452 inputs (`invsqrt_audit.cpp`, output CSV):
  1,782 static Toffoli-like gates: 1,700 CCX + 28 CCZ + 54 CSWAP.
  1,293 unconditional gates; 489 conditional; mean active gate count 1,431.31 matches official 1,431.89.
  81 implied-control gates; 28 CCX gates fire (control product=1) on <=300 inputs.
- Tested deleting or replacing each of 28 rare CCX gates with CX on either control over affected inputs:
  18 passed small affected-input check, but all-input functional restoration/dirty check passed 0/56 edits.
  Conclusion: no free invsqrt Toffoli edit in current6b4; agrees with public negative audit.

## Plan / highest-value implementation targets
1. **invsqrt Q35 + rotation-overflow**: adapt generator/deferred-phase/Fusion search from invsqrt_generator /
   themBones source; need END/Estrin wire re-bracketing to remove one live qubit; target +0.317 GM Q35 and
   +0.13-0.18 GM overflow fix.
2. **Chemistry transition-chain XAG compiler**: lift all15 loaders with incoming words; implement table-general
   sign-flip-chain/relation compiler; test Track C cross-loader redistribution; co-design R8 B127 C46 shape
   and retrain/refit chemistry; target L<=3201 (34.0) / <=2933 (34.5) on R8 shape.
3. **Chemistry weight/refit tiny**: assemble public `3bff55d0c621` gives ~1.8e-11 local GM improvement only;
   not material unless combined with loader/table change.
4. **DQI**: rare-failure/guard audit or new bilinear decomposition; low expected score per effort but possible
   +0.05-0.15 if failure branch fixed.

## Latest public picks (2026-12-20 14:11, dataset version 61)
- invsqrt `25090d7b9d85` (Atakan Aldemir) cost 60,049.040911
- DQI `480869d9e6ed` (Atakan Aldemir) zero-failure cost 304,980,703,516.56
- chemistry `8be771c31ca7` (varianceofx) cost 244,110,047.132269
- Projected local GM 33.6482383976; submitted ref 60171977 (pending).
