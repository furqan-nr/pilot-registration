"""Fault 11940, Qiskit 1.2.4. Input of test/python/circuit/test_instruction_repeat.py at the fix commit 6ebb7aa57:
TestRepeatInt1Q::test_conditional, TestRepeatInt2Q::test_conditional, TestRepeatIntMeasure::test_measure_conditional.
Removed: the expected condition and the expected definition."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    from qiskit import ClassicalRegister, QuantumCircuit
    from qiskit.circuit import Measure
    from qiskit.circuit.library import CXGate, SGate
    for name, test, make in (("1q", "TestRepeatInt1Q::test_conditional", SGate), ("2q", "TestRepeatInt2Q::test_conditional", CXGate),
                             ("measure", "TestRepeatIntMeasure::test_measure_conditional", Measure)):
        with k.unit(name, test):
            cr = ClassicalRegister(3, "cr")
            gate = k.call("repeat", lambda: make().c_if(cr, 7).repeat(5))
            k.see("condition", gate.condition)
            qc = QuantumCircuit(gate.num_qubits, gate.num_clbits); qc.add_register(cr)      # the gate alone in a circuit, as reference
            qc.append(gate, range(gate.num_qubits), range(gate.num_clbits))
            k.call("definition", lambda: gate.definition, inp=qc)
if __name__ == "__main__": main(units)
