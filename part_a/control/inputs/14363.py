"""Fault 14363 (Rust), Qiskit 2.1.2. Input of test/python/circuit/library/test_iqp.py at the fix commit 6ca3d22bc:
TestIQPLibrary::test_iqp, both rows. Removed: the expected circuit. The input is a table of integers, not a circuit."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    import numpy as np
    from qiskit.circuit.library import IQP, iqp
    table = np.array([[6, 5, 1], [5, 4, 3], [1, 3, 2]])
    with k.unit("function", "TestIQPLibrary::test_iqp"): k.call("iqp", lambda: iqp(table))
    with k.unit("class", "TestIQPLibrary::test_iqp"): k.call("IQP", lambda: IQP(table))
if __name__ == "__main__": main(units)
