"""Fault 14938, Qiskit 2.2.3. Input of test/python/transpiler/test_vf2_layout.py and test_vf2_post_layout.py at the fix commit 2577bc182:
TestVF2LayoutSimple::test_complete_layout_with_idle_qubits (rows 3 and 4 trigger) and TestVF2PostLayout::test_complete_layout_with_idle_qubits
(rows 1 to 4). Removed: the rule that no qubit is left without a place. The recorded layout is read, as in the test."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import itertools
from kit import main
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.circuit import Qubit
    from qiskit.circuit.library import CXGate
    from qiskit.transpiler import CouplingMap
    from qiskit.transpiler.passes.layout.vf2_layout import VF2Layout
    from qiskit.transpiler.passes.layout.vf2_post_layout import VF2PostLayout
    from qiskit.transpiler.target import InstructionProperties, Target
    rows = list(enumerate(itertools.product((-1, 12), (True, False)), 1))
    def go(P, qc, target, key, seed, strict, basis, cmap):
        ps = {}; pass_ = P(target=target, seed=seed, strict_direction=strict)
        k.call("pass", lambda: pass_(qc, property_set=ps), inp=qc, compile=True, basis=basis, cmap=cmap)
        k.see(key, [ps[key][q] if q in ps[key] else None for q in qc.qubits])
    for i, (seed, strict) in rows[2:]:
        with k.unit(f"vf2_row{i}", "TestVF2LayoutSimple::test_complete_layout_with_idle_qubits"):
            qc = QuantumCircuit([Qubit() for _ in range(3)]); qc.cx(0, 1)
            target = Target.from_configuration(num_qubits=3, basis_gates=["sx", "rz", "cx"], coupling_map=CouplingMap.from_line(3))
            go(VF2Layout, qc, target, "layout", seed, strict, ["sx", "rz", "cx"], CouplingMap.from_line(3))
    for i, (seed, strict) in rows:
        with k.unit(f"vf2post_row{i}", "TestVF2PostLayout::test_complete_layout_with_idle_qubits"):
            qc = QuantumCircuit(3); qc.cx(0, 1); target = Target(3)
            target.add_instruction(CXGate(), properties={(0, 1): InstructionProperties(error=1e-1), (1, 0): InstructionProperties(error=1e-1), (2, 1): InstructionProperties(error=1e-8)})
            go(VF2PostLayout, qc, target, "post_layout", seed, strict, ["cx"], CouplingMap([(0, 1), (1, 0), (2, 1)]))
if __name__ == "__main__": main(units)
