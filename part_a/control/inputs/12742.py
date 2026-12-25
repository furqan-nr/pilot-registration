"""Fault 12742, Qiskit 1.2.4. Input of test/python/circuit/test_controlled_gate.py and test_rust_equivalence.py at the fix commit d86f99585:
TestControlledGate::test_special_cases_equivalent_to_controlled_base_gate and TestRustGateEquivalence::test_matrix.
Each subtest is one unit. Removed: every comparison, the naive operator built as expected value, and Operator(...) around the gate.
Kept: to_matrix() and definition of the gate under test, and _to_matrix of the Rust gate."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    import numpy as np
    from qiskit import QuantumCircuit
    from qiskit.circuit import library as L
    from qiskit.circuit.library import get_standard_gate_name_mapping
    pi = np.pi
    alone = lambda g: (lambda qc: (qc.append(g, range(g.num_qubits)), qc)[1])(QuantumCircuit(g.num_qubits))
    gates = [L.CXGate(), L.CCXGate(), L.C3XGate(), L.C4XGate(), L.MCXGate(5), L.CYGate(), L.CZGate(), L.CPhaseGate(pi / 7), L.MCPhaseGate(pi / 7, 2), L.CSwapGate(),
             L.CSXGate(), L.C3SXGate(), L.CHGate(), L.CU1Gate(pi / 7), L.MCU1Gate(pi / 7, 2), L.CUGate(pi / 7, pi / 5, pi / 3, 0), L.CU3Gate(pi / 7, pi / 5, pi / 3),
             L.CRXGate(pi / 7), L.CRYGate(pi / 7), L.CRZGate(pi / 7)]
    for j, g in enumerate(gates):
        with k.unit(f"special_{j:02d}_{type(g).__name__}", "TestControlledGate::test_special_cases_equivalent_to_controlled_base_gate"):
            if not isinstance(g, (L.MCXGate, L.MCPhaseGate, L.MCU1Gate)): k.call("to_matrix", g.to_matrix, inp=alone(g))
            if not isinstance(g, L.CXGate): k.call("definition", lambda: g.definition, inp=alone(g))
    std = get_standard_gate_name_mapping(); std.update({"mcx": L.C3XGate()})
    qc = QuantumCircuit(5)                                       # setUp of the test: fills the cache of gate classes
    for g in std.values():
        if getattr(g, "_standard_gate", None):
            if g.params: g = g.base_class(*[pi] * len(g.params))
            qc.append(g, list(range(g.num_qubits)))
    for name, g in std.items():
        s = getattr(g, "_standard_gate", None)
        if s is None: continue
        with k.unit(f"rust_{name}", "TestRustGateEquivalence::test_matrix"):
            params = [0.1] * s._num_params(); py = g.base_class(*params)
            k.call("to_matrix", py.to_matrix, inp=alone(py))
            k.call("rust _to_matrix", lambda: s._to_matrix(params), inp=alone(py))
if __name__ == "__main__": main(units)
