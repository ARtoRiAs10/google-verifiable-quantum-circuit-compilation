"""Exact replay of a loader family through the official dfthcsos circuit recovery."""
from __future__ import annotations
import hashlib, sys
from pathlib import Path
import numpy as np
from .core import ensure_paths

def load_kickmix_circuits(paths):
    ensure_paths()
    import kickmix as km
    return [km.Circuit.from_file(str(p)) for p in paths]

def replay_family(paths, rows: int, num_angles: int = 75, shots_per_address: int = 1, seed: int = 12345):
    ensure_paths()
    from dfthcsos.scoreinfra.circuits import recover_words_from_circuits
    circs = load_kickmix_circuits(paths)
    words, layout, toffoli = recover_words_from_circuits(
        circs, num_vectors=rows, num_angles=num_angles,
        shots_per_address=shots_per_address, seed=seed)
    return {"status": "PASS", "words_shape": list(words.shape), "toffoli": float(toffoli),
            "qubits": int(max(c.num_qubits for c in circs)), "J": int(layout.batch_size),
            "brot": int(layout.brot), "words_sha256": hashlib.sha256(words.astype(np.int64).tobytes()).hexdigest()}, words
