"""Fault 13634 (Rust), Qiskit 1.4.6. Input of test/python/circuit/library/test_evolution_gate.py and test_evolved_op_ansatz.py at the fix commit
b98e0d0cb: TestEvolutionGate::test_all_identity, test_global_phase, TestHamiltonianVariationalAnsatz::test_evolution_with_identity.
Removed: the expected circuits and the exact matrix exponential."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.circuit import Parameter
    from qiskit.circuit.library import PauliEvolutionGate, hamiltonian_variational_ansatz
    from qiskit.quantum_info import SparsePauliOp
    I, X = SparsePauliOp("I"), SparsePauliOp("X")
    alone = lambda g: (lambda qc: (qc.append(g, range(g.num_qubits)), qc)[1])(QuantumCircuit(g.num_qubits))
    T = "TestEvolutionGate::"
    with k.unit("all_identity", T + "test_all_identity"):
        ref = alone(PauliEvolutionGate(I ^ I, time=1))
        k.call("definition", lambda: PauliEvolutionGate(I ^ I, time=1).definition, inp=ref)
    with k.unit("global_phase", T + "test_global_phase"):
        pauli = (X ^ X) + (I ^ I) + (I ^ X); time = Parameter("t"); evo = PauliEvolutionGate(pauli, time=time)
        d = k.call("definition", lambda: evo.definition, inp=alone(PauliEvolutionGate(pauli, time=time)), bind={"t": 1.76123})
        k.call("assign_parameters", lambda: d.assign_parameters([1.76123]))
    with k.unit("ansatz", "TestHamiltonianVariationalAnsatz::test_evolution_with_identity"):
        a = k.call("hamiltonian_variational_ansatz", lambda: hamiltonian_variational_ansatz(SparsePauliOp(["III", "IZZ", "IXI"]), reps=1))
        k.call("assign_parameters", lambda: a.assign_parameters([1, 1]))
if __name__ == "__main__": main(units)
