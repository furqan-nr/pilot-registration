"""Fault 14330, Qiskit 2.1.2. Input of test/python/compiler/test_transpiler.py at the fix commit bf828a77b:
TestTranspile::test_stretch_integration_with_alignment, all 8 rows. The test has no assertion."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import itertools
from kit import main
def units(k):
    from qiskit import QuantumCircuit, transpile
    from qiskit.circuit import ForLoopOp, IfElseOp, SwitchCaseOp, WhileLoopOp
    from qiskit.circuit.classical import expr
    from qiskit.providers import BackendV2, Options
    from qiskit.transpiler import CouplingMap, Target
    from qiskit.transpiler.timing_constraints import TimingConstraints
    class AlignmentBackend(BackendV2):
        def __init__(self, num_qubits, control_flow=False):
            super().__init__()
            self._target = Target.from_configuration(basis_gates=["rz", "sx", "cx", "delay", "measure"], coupling_map=CouplingMap.from_line(num_qubits),
                timing_constraints=TimingConstraints(granularity=2, min_length=4, pulse_alignment=4, acquire_alignment=4))
            if control_flow:
                for op, name in ((IfElseOp, "if_else"), (ForLoopOp, "for_loop"), (WhileLoopOp, "while_loop"), (SwitchCaseOp, "switch_case")): self._target.add_instruction(op, name=name)
        target = property(lambda self: self._target)
        max_circuits = property(lambda self: 1)
        @classmethod
        def _default_options(cls): return Options()
        def run(self, run_input, **_options): pass
    for i, (lv, cf) in enumerate(itertools.product([0, 1, 2, 3], [False, True]), 1):
        with k.unit(f"row{i}_level{lv}_controlflow{int(cf)}", "TestTranspile::test_stretch_integration_with_alignment"):
            backend = AlignmentBackend(4, control_flow=cf)
            qc = QuantumCircuit(3, 3); a = qc.add_stretch("a"); qc.h(0); qc.cz(0, 1); qc.cz(1, 2); qc.delay(a, 0); qc.delay(expr.mul(2, a), 1); qc.measure([0, 1, 2], [0, 1, 2])
            if cf:
                with qc.if_test((qc.clbits[0], False)): qc.delay(a, 2)
            k.call("transpile", lambda: transpile(qc, backend, optimization_level=lv), inp=qc, compile=True,
                   basis=["rz", "sx", "cx", "delay", "measure"] + (["if_else", "for_loop", "while_loop", "switch_case"] if cf else []), cmap=CouplingMap.from_line(4))
if __name__ == "__main__": main(units)
