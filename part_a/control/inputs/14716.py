"""Fault 14716, Qiskit 2.2.3. Input of test/python/dagcircuit/test_dagcircuit.py at the fix commit 925f1441b:
TestDagEquivalence::test_boxop_neq. Removed: assertNotEqual. The comparisons themselves are the calls under test and are kept."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.circuit import BoxOp
    from qiskit.dagcircuit import DAGOpNode
    with k.unit("boxop_neq", "TestDagEquivalence::test_boxop_neq"):
        qc = QuantumCircuit()
        for tag, (d2, u2) in (("unit", (300.0, "ms")), ("duration", (200.0, "dt"))):
            b1, b2 = BoxOp(body=qc, duration=300.0, unit="dt"), BoxOp(body=qc, duration=d2, unit=u2)
            n1, n2 = DAGOpNode(op=b1, qargs=(), cargs=()), DAGOpNode(op=b2, qargs=(), cargs=())
            k.call(f"node != ({tag})", lambda: n1 != n2)
            c1, c2 = QuantumCircuit(), QuantumCircuit(); c1.append(b1); c2.append(b2)
            k.call(f"circuit != ({tag})", lambda: c1 != c2)
if __name__ == "__main__": main(units)
