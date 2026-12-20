#!/usr/bin/env python3
"""One-command Phase 0/1 reproduction: table metrics, public loader anatomy, open baseline prices."""
from __future__ import annotations
import argparse, json, os
from pathlib import Path
import numpy as np
import sys
# allow running as script
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from loaderlab.core import load_angle_table, table_stats, official_chem_metrics_from_words, price_bltc_thembones
from loaderlab.analyze import analyze_circuit

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default="/tmp/qcc_newout/picks92/factorizations/92b0162b6037.npz")
    ap.add_argument("--public-loader", default="/tmp/qcc_newout/cur_extract/dfthcsos/angle_k_0.kmb")
    ap.add_argument("--json", default=None)
    ap.add_argument("--skip-price", action="store_true")
    a = ap.parse_args()
    t = load_angle_table(a.table)
    report = {"table": table_stats(t), "official_metrics_words": official_chem_metrics_from_words(a.table)}
    if Path(a.public_loader).exists():
        report["public_slot0_anatomy"] = analyze_circuit(a.public_loader)
    if not a.skip_price:
        report["thembones_price_slot0_only"] = price_bltc_thembones(t.words, slots=[0], seeds=(0,), effort=2)
    print(json.dumps(report, indent=2, default=str))
    if a.json: Path(a.json).write_text(json.dumps(report, indent=2, default=str)+"\n")

if __name__ == "__main__":
    main()
