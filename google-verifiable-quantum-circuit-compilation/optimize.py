"""Local dfthcsos optimizer/validator for the quantum circuit competition.

Run from this folder (uses the official starter_kit):
    ../.venv/bin/python optimize.py --system Fe2S2-20o30e --quick

It reproduces the notebook logic:
  * check baselines
  * sweep brot/tree/batch-size/rounding using the exact verifier
  * write the best circuit family and a summary table
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "starter_kit"
sys.path.insert(0, str(KIT))

from starter.task1_factorization.check_factorization import check_factorization
from starter.task1_factorization.solution_io import BASELINES_DIRECTORY, read_factorization
from starter.task2_angles.encode import ROUNDING, TREES, encode_inputs
from starter.task2_angles.trees import log_depth_tree_edges, path_tree_edges
from starter.task3_circuits.build_circuits import build_submission
from verifier.reference import load_systems
from verifier.score import evaluate_inputs, load_inputs, score_from_metrics


def quick_rank(system: str, baseline: Path, tree: str, brot: int, rounding: str):
    """Fast proxy: lambda_eff only (no circuit build). Exact accuracy gates."""
    params, _ = read_factorization(baseline)
    inputs = load_inputs(system, params)
    edges = TREES[tree](inputs.num_orbitals)
    words = encode_inputs(inputs, edges, brot, rounding)
    metrics = evaluate_inputs(inputs, words, edges, brot)
    return score_from_metrics(metrics), metrics


def main():
    systems = load_systems()
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="Fe2S2-20o30e", choices=sorted(systems))
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    args = ap.parse_args()
    system = args.system
    baseline = BASELINES_DIRECTORY / systems[system]["baseline"]
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)

    print(f"=== {system} baseline factorization ===")
    base_res = check_factorization(system, baseline)
    print(f"lambda_eff={base_res['lambda_eff']:.6f} error_2={base_res['error_2']*1e3:.3f} mHa")

    brots = [12, 14, 16] if args.quick else [10, 12, 14, 16, 18, 20]
    js = [4, 5] if args.quick else [2, 4, 5, 8, 10]
    trees = ["log_depth", "path"]
    rounds = ["nearest", "floor"]
    rows = []
    for tree in trees:
        for brot in brots:
            for rounding in rounds:
                proxy, metrics = quick_rank(system, baseline, tree, brot, rounding)
                rows.append({"tree": tree, "brot": brot, "rounding": rounding,
                             "proxy": float(proxy), "error_2_mHa": float(metrics["error_2"] * 1e3),
                             "lambda_eff": float(metrics["lambda_eff"])})
    rows.sort(key=lambda r: r["proxy"])
    print("Top proxy (tree, brot, rounding):", rows[:5])

    # Build only the best candidate (exact score includes circuit Toffoli/qubits).
    best = rows[0]
    print("Building circuits for best candidate:", best)
    t0 = time.time()
    summary = build_submission(system, baseline, tree=best["tree"], brot=best["brot"],
                               batch_size=js[len(js)//2], rounding=best["rounding"],
                               output_directory=out_root / system, overwrite=True)
    print(f"built in {time.time()-t0:.1f}s  score={summary['score']:.6g}")
    (out_root / f"{system}_sweep.json").write_text(json.dumps({"baseline": base_res, "rows": rows,
                                                               "built": summary}, indent=2, default=float))
    print("wrote", out_root / f"{system}_sweep.json")


if __name__ == "__main__":
    main()
