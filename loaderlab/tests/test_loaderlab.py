import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from loaderlab.core import load_angle_table, table_stats
from loaderlab.analyze import analyze_circuit

def test_table_shape_and_batches():
    t = load_angle_table("/tmp/qcc_newout/picks92/factorizations/92b0162b6037.npz")
    st = table_stats(t)
    assert st["rows"] == 1219 and st["outputs"] == 75 and st["R"] == 9 and st["B"] == 127
    assert t.batch(0).shape == (1219, 5)
    assert t.delta(0).shape == (1219, 5)

def test_public_slot0_anatomy():
    a = analyze_circuit("/tmp/qcc_newout/cur_extract/dfthcsos/angle_k_0.kmb")
    assert a["num_qubits"] == 128
    assert a["parsed_gates"] > 10000
    assert a["static_toffoli_like"] > 0

if __name__ == "__main__":
    test_table_shape_and_batches(); test_public_slot0_anatomy(); print("2 tests passed")
