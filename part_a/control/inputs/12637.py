"""Fault 12637, Qiskit 1.2.4. Input of test/python/dagcircuit/test_dagcircuit.py at the fix commit 67fd35a2e:
TestReplaceBlock::test_invalid_replacement_size. Removed: assertRaises(DAGCircuitError). The call is kept and may raise."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import XGate
    from qiskit.converters import circuit_to_dag
    with k.unit("invalid_size", "TestReplaceBlock::test_invalid_replacement_size"):
        qc = QuantumCircuit(2); qc.x(range(2))
        dag = circuit_to_dag(qc); to_replace = list(dag.op_nodes())
        idx_map = {node.qargs[0]: i for i, node in enumerate(to_replace)}
        k.call("replace_block_with_op", lambda: type(dag.replace_block_with_op(to_replace, XGate(), idx_map)).__name__, may_raise=True)
if __name__ == "__main__": main(units)
