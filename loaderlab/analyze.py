"""Anatomy of a public .kmb loader circuit."""
from __future__ import annotations
import re
from collections import Counter
import numpy as np
from .core import ensure_paths

def analyze_circuit(path: str, num_qubits: int | None = None) -> dict:
    ensure_paths()
    import kickmix as km
    c = km.Circuit.from_file(str(path))
    lines = str(c).splitlines()
    hist = Counter(); parsed = 0; qubit_touch = Counter()
    for ln in lines:
        if ln.startswith(("APPEND_TO_REGISTER", "REGISTER")):
            continue
        toks = ln.split()
        if len(toks) < 2: continue
        kind = toks[0]; hist[kind] += 1; parsed += 1
        for t in toks:
            if t.startswith("q"):
                try: qubit_touch[int(t[1:])] += 1
                except ValueError: pass
    st = c.operation_statistics()
    regs = {name: len(qs) for name, qs in c.register_data.items()}
    return {
        "path": str(path), "num_qubits": int(c.num_qubits), "parsed_gates": parsed,
        "static_toffoli_like": int(st.num_toffoli_like), "static_t_like": int(st.num_t_like),
        "instructions": int(st.num_instructions), "reaction_depth": int(c.reaction_depth()),
        "gate_histogram": dict(hist.most_common()),
        "registers": regs, "qubits_touched": len(qubit_touch),
    }

def compare_public_family(public_dir: str, open_dir: str | None = None, slots=None) -> list[dict]:
    from pathlib import Path
    pub = sorted(Path(public_dir).glob("angle_k_*.kmb"))
    if slots is not None: pub = [p for p in pub if int(re.search(r"angle_k_(\d+)", p.name).group(1)) in set(slots)]
    rows = []
    for p in pub:
        k = int(re.search(r"angle_k_(\d+)", p.name).group(1))
        a = analyze_circuit(str(p))
        r = {"slot": k, "public_toffoli": a["static_toffoli_like"], "public_qubits": a["num_qubits"],
             "public_ops": a["instructions"], "public_depth": a["reaction_depth"]}
        if open_dir:
            q = Path(open_dir) / f"angle_k_{k}.kmx"
            q2 = Path(open_dir) / f"angle_k_{k}.kmb"
            if q.exists() or q2.exists():
                b = analyze_circuit(str(q if q.exists() else q2))
                r.update(open_toffoli=b["static_toffoli_like"], open_qubits=b["num_qubits"],
                         delta=r["public_toffoli"] - b["static_toffoli_like"])
        rows.append(r)
    return rows
