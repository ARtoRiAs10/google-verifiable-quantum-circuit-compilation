"""Core table / baseline utilities for loaderlab."""
from __future__ import annotations
import hashlib, json, os, sys, time
from dataclasses import dataclass
from pathlib import Path
import numpy as np

DEFAULT_KICKMIX = "/tmp/qcc_out/kickmix_engine"
DEFAULT_VERIFIER = "/tmp/qcc_comp/verifiers"
DEFAULT_BLTC = "/tmp/bltc/python/bltc"
DEFAULT_THEMBONES = "/tmp/danishlynxthembones_vqcc-thembones-milestone-generators/chem/tools"

def ensure_paths():
    for p in (os.environ.get("KICKMIX_ENGINE", DEFAULT_KICKMIX),
              os.environ.get("VERIFIER_ROOT", DEFAULT_VERIFIER),
              os.environ.get("BLTC_PY", DEFAULT_BLTC)):
        if p and os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)

@dataclass
class AngleTable:
    words: np.ndarray
    tree_edges: np.ndarray | None
    path: str | None = None
    sha256: str | None = None
    R: int | None = None
    B: int | None = None

    @property
    def rows(self): return int(self.words.shape[0])
    @property
    def n_outputs(self): return int(self.words.shape[1])
    @property
    def batches(self): return int(np.ceil(self.n_outputs / 5))

    def batch(self, k: int, J: int = 5) -> np.ndarray:
        out = np.zeros((self.rows, J), dtype=np.int64)
        cols = self.words[:, k*J:(k+1)*J]
        out[:, :cols.shape[1]] = cols
        return out

    def delta(self, k: int, J: int = 5) -> np.ndarray:
        prev = np.zeros((self.rows, J), dtype=np.int64) if k == 0 else self.batch(k-1, J)
        return self.batch(k, J) ^ prev

def load_angle_table(path: str | Path, R: int | None = None, B: int | None = None) -> AngleTable:
    path = Path(path)
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    with np.load(path, allow_pickle=False) as z:
        words = np.asarray(z["angle_words"], dtype=np.int64)
        tree = np.asarray(z["tree_edges"], dtype=np.int64) if "tree_edges" in z.files else None
        if R is None or B is None:
            if "U" in z.files and z["U"].ndim == 3:
                R, B = int(z["U"].shape[0]), int(z["U"].shape[1])
            elif "W" in z.files and z["W"].ndim == 3:
                R, B = int(z["W"].shape[0]), int(z["W"].shape[1])
    return AngleTable(words=words, tree_edges=tree, path=str(path), sha256=sha, R=R, B=B)

def table_stats(t: AngleTable) -> dict:
    vals = np.unique(t.words)
    return {
        "rows": t.rows, "outputs": t.n_outputs, "batches_J5": t.batches,
        "R": t.R, "B": t.B, "A_expected": (76 + t.R*t.B) if (t.R and t.B) else None,
        "word_min": int(vals.min()), "word_max": int(vals.max()), "word_unique": int(len(vals)),
        "bit6_eq_bit5_frac": float(np.mean(((t.words >> 6) & 1) == ((t.words >> 5) & 1))),
        "sha256": t.sha256,
    }

def official_chem_metrics_from_words(table_path: str | Path) -> dict:
    ensure_paths()
    from dfthcsos.verify import load_inputs, evaluate_words
    with np.load(table_path, allow_pickle=False) as z:
        params = {k: np.asarray(z[k]) for k in z.files}
    words = params["angle_words"]
    tree = params["tree_edges"]
    inp = load_inputs(params)
    m = evaluate_words(inp, words, tree, 7)
    out = {k: float(v) for k, v in m.items() if isinstance(v, (int, float, np.floating, bool))}
    out["brot"] = 7
    return out

def price_bltc_thembones(words: np.ndarray, slots=None, seeds=(0,), effort=2) -> dict:
    ensure_paths()
    import builders as BL
    w = np.asarray(words, dtype=np.uint8)
    if slots is None: slots = range(int(np.ceil(w.shape[1] / 5)))
    out = {}
    for k in slots:
        _, st = BL.build("thembones", int(k), w, J=5, brot=7, seeds=seeds, effort=effort)
        out[int(k)] = {"toffoli": int(st["toffoli"]), "builder": st.get("builder"), "seed": st.get("seed")}
    out["per_pass"] = int(sum(v["toffoli"] for k, v in out.items() if isinstance(k, int)))
    return out

def price_tensorqrom_family(words: np.ndarray, lowbits: int = 4, trials: int = 1, seed: int = 0) -> dict:
    """Price tensorqrom on a signed-gauge table (bit(brot-1)==bit(brot-2))."""
    ensure_paths()
    import tensorqrom as tq, fourqrom
    w = np.asarray(words, dtype=np.int64)
    if not np.all(((w >> 6) & 1) == ((w >> 5) & 1)):
        raise ValueError("tensorqrom requires signed gauge (bit6 == bit5 for brot7)")
    rows = w.shape[0]; J = 5; K = int(np.ceil(w.shape[1] / J)); nsel = max(1, (rows - 1).bit_length())
    deltas = list(fourqrom.batch_deltas(w, J))
    out = {}
    for k, d in enumerate(deltas):
        C = tq.anf_tensor(d, 7, lowbits)
        perm, sz = tq.coded_layout([], J, 7, [])
        terms = tq.shared(C, list(sz), trials=trials, seed=seed)
        try:
            circ = tq.build_circuit(d, terms, nsel, 7, lowbits)
            q = circ.num_qubits
        except Exception:
            terms = tq.shared(C, list(sz), trials=trials, seed=seed, groups=tq.low_groups(lowbits))
            circ = tq.build_circuit(d, terms, nsel, 7, lowbits, groups=tq.low_groups(lowbits), scratch=True)
            q = circ.num_qubits
        out[k] = {"cost": int(tq.cost(terms, lowbits, -(-rows // (1 << lowbits)))), "qubits": int(q)}
    out["per_pass_proj"] = int(sum(v["cost"] for k, v in out.items() if isinstance(k, int)))
    return out
