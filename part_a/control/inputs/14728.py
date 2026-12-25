"""Fault 14728, Qiskit 2.2.3. Input of test/python/circuit/test_controlled_gate.py and test/python/synthesis/test_multi_controlled_synthesis.py at the
fix commit f65ba34ce: TestControlledAnnotatedGate::test_controlled_x, test_controlled_cx, TestMCSynthesisCorrectness::test_create_open_controlled_mcx_gates,
TestMCSynthesisCounts::test_open_controlled_x_family_gates_count, test_open_controlled_mcx_gates_count, only the 116 triggering rows.
Removed: the expected type, the expected gate, the allowed number of cx gates and the Operator(...) comparisons."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import itertools
from kit import main
CORRECT = [43, 49, 61, 67, 79, 85]
MCX = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 39, 40, 41, 42, 44, 45, 46, 47, 48, 50, 51, 52, 53, 54, 56, 57, 58, 59, 60, 62, 63, 64, 65, 66, 68, 69, 70, 71,
       72, 74, 75, 76, 77, 78, 80, 81, 82, 83, 84, 86, 87, 88, 89, 90]
FAMILY = list(range(2, 91, 2))
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.circuit.library import C3XGate, C4XGate, CCXGate, CXGate, MCXGate, XGate
    from qiskit.transpiler import generate_preset_pass_manager
    for name, c in (("x", XGate), ("cx", CXGate)):
        with k.unit(f"controlled_{name}", f"TestControlledAnnotatedGate::test_controlled_{name}"):
            k.call("control(annotated=False)", lambda: c().control(annotated=False)); k.call("control(annotated=True)", lambda: c().control(annotated=True))
    S = "TestMCSynthesisCounts::"
    pm = generate_preset_pass_manager(optimization_level=0, basis_gates=["u", "cx"], seed_transpiler=12345, qubits_initially_zero=False)        # setUp of the test
    def count(cgate):
        qc = QuantumCircuit(cgate.num_qubits); qc.append(cgate, qc.qubits)
        out = k.call("pm.run", lambda: pm.run(qc), inp=qc, compile=True, basis=["u", "cx"]); k.see("cx count", out.count_ops()["cx"])
    rest = list(itertools.product([None, 0, 1], [2], [None, 1, 2], [False, True]))
    mcx = [(n, *r) for n in [1, 2, 3, 4, 5] for r in rest]
    fam = [(c, *r) for c in (XGate, CXGate, CCXGate, C3XGate, C4XGate) for r in rest]
    for i in CORRECT:
        n, s, m, t, a = mcx[i - 1]
        with k.unit(f"open_mcx_{i:02d}", "TestMCSynthesisCorrectness::test_create_open_controlled_mcx_gates"):
            k.call("control", lambda: MCXGate(num_ctrl_qubits=n, ctrl_state=s).control(num_ctrl_qubits=m, ctrl_state=t, annotated=a))
    for i in FAMILY:
        c, s, m, t, a = fam[i - 1]
        with k.unit(f"count_family_{i:02d}", S + "test_open_controlled_x_family_gates_count"):
            count(k.call("control", lambda: (c() if c is XGate else c(ctrl_state=s)).control(num_ctrl_qubits=m, ctrl_state=t, annotated=a)))
    for i in MCX:
        n, s, m, t, a = mcx[i - 1]
        with k.unit(f"count_mcx_{i:02d}", S + "test_open_controlled_mcx_gates_count"):
            count(k.call("control", lambda: MCXGate(num_ctrl_qubits=n, ctrl_state=s).control(num_ctrl_qubits=m, ctrl_state=t, annotated=a)))
if __name__ == "__main__": main(units)
