"""Fault 16054 (Rust), Qiskit 2.4.2. Input of test/python/transpiler/test_remove_identity_equivalent.py at the fix commit 16c808857:
TestRemoveIdentityEquivalent::test_no_panic_on_parametervector_phase. Removed: the expected circuit."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    from qiskit.circuit import ParameterVector, QuantumCircuit
    from qiskit.transpiler.passes import RemoveIdentityEquivalent
    with k.unit("parametervector_phase", "TestRemoveIdentityEquivalent::test_no_panic_on_parametervector_phase"):
        pv = ParameterVector("v", 1); qc = QuantumCircuit(1, global_phase=pv[0]); qc.rz(0.0, 0)
        k.call("pass", lambda: RemoveIdentityEquivalent()(qc), inp=qc, compile=True)
if __name__ == "__main__": main(units)
