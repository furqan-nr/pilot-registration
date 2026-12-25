"""Fault 12752, Qiskit 1.4.6. Input of test/python/circuit/test_annotated_operation.py and test_controlled_gate.py at the fix commit 1512535a9:
TestAnnotatedOperationClass::test_params_access, test_binding_annotated_gate, test_invalid_params_access, and
TestControlledGate::test_mc_failure_without_annotation (all 11 gates). Removed: expected parameters, counts and errors."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from inspect import Parameter as P, signature
from kit import main
def units(k):
    from qiskit import QuantumCircuit, transpile
    from qiskit.circuit import Parameter
    from qiskit.circuit import library as L
    from qiskit.circuit.annotated_operation import AnnotatedOperation, InverseModifier
    from qiskit.quantum_info import Operator
    with k.unit("binding", "TestAnnotatedOperationClass::test_binding_annotated_gate"):
        annotated = L.RXGate(Parameter("p")).control(2, annotated=True)
        qc = QuantumCircuit(annotated.num_qubits); qc.h(qc.qubits); qc.append(annotated, qc.qubits)
        k.see("num_parameters", qc.num_parameters)
        bound = k.call("assign_parameters", lambda: qc.assign_parameters([0.321]))
        k.see("bound.num_parameters", bound.num_parameters)
    with k.unit("invalid_params", "TestAnnotatedOperationClass::test_invalid_params_access"):
        annotated = AnnotatedOperation(Operator(L.SGate()), InverseModifier())
        k.call("read params", lambda: len(annotated.params))
        k.call("set params", lambda: setattr(annotated, "params", [1.2]), may_raise=True)
        k.call("validate_parameter", lambda: annotated.validate_parameter(1.2), may_raise=True)
    with k.unit("params_access", "TestAnnotatedOperationClass::test_params_access"):
        p, q = Parameter("p"), Parameter("q")
        annotated = L.UGate(0.2, -1, p).control(10, annotated=True)
        k.call("read params", lambda: [str(x) for x in annotated.params])
        k.call("set params", lambda: setattr(annotated, "params", [q, 131, -1.2]))
        k.call("read params again", lambda: [str(x) for x in annotated.params])
    free = lambda f: [n for n, x in signature(f).parameters.items() if x.default == P.empty and x.kind != P.VAR_POSITIONAL and n != "self"]   # test/python/circuit/gate_utils.py
    for c in (L.RXGate, L.RYGate, L.RZGate, L.RXXGate, L.RYYGate, L.RZXGate, L.RZZGate, L.UGate, L.U3Gate, L.XXMinusYYGate, L.XXPlusYYGate):
        with k.unit(f"mc_{c.__name__}", "TestControlledGate::test_mc_failure_without_annotation"):
            params = [Parameter("theta")] + (len(free(c.__init__)) - 1) * [1.234]
            k.call("control(5, annotated=False)", lambda: type(c(*params).control(5, annotated=False)).__name__, may_raise=True)
            mc = k.call("control(5)", lambda: c(*params).control(5))
            qc = QuantumCircuit(mc.num_qubits); qc.append(mc, qc.qubits)
            bound = k.call("assign_parameters", lambda: qc.assign_parameters([0.5123]))
            out = k.call("transpile", lambda: transpile(bound, basis_gates=["u", "cx"], optimization_level=0), inp=bound, compile=True, basis=["u", "cx"])
            k.see("num_parameters", out.num_parameters)
if __name__ == "__main__": main(units)
