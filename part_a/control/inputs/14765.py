"""Fault 14765 (Rust), Qiskit 2.1.2. Input of test/python/transpiler/test_target.py at the fix commit 132636541:
TestTarget::test_instruction_supported_parameters. Removed: assertTrue and assertFalse. The queries are the calls under test and are kept.
fake_mumbai_v2.py is the helper file of the test, copied without change from the same commit."""
import sys, pathlib; sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1]), str(pathlib.Path(__file__).resolve().parent)]
from kit import main
def units(k):
    import math
    from fake_mumbai_v2 import FakeMumbaiFractionalCX
    from qiskit.circuit import Measure, Parameter
    from qiskit.circuit.library import CCXGate, CXGate, ECRGate, RXGate, RYGate, RZGate, RZXGate, UGate
    from qiskit.transpiler import Target
    with k.unit("supported", "TestTarget::test_instruction_supported_parameters"):
        q = math.pi / 4; A = lambda: [Parameter("angle")]; th = Parameter("theta")
        ideal = Target(num_qubits=3, description="Ideal Simulator")
        for g in (UGate(th, Parameter("phi"), Parameter("lam")), RXGate(th), RYGate(th), RZGate(th), CXGate(), ECRGate(), CCXGate(), Measure()): ideal.add_instruction(g, {None: None})
        m = FakeMumbaiFractionalCX().target
        for i, (t, a, kw) in enumerate((
            (m, (), dict(qargs=(0, 1), operation_class=RZXGate, parameters=[q])), (m, (), dict(qargs=(0, 1), operation_class=RZXGate)),
            (m, (), dict(operation_class=RZXGate, parameters=[q])), (m, ("rzx",), dict(parameters=[q])), (m, ("rz",), dict(parameters=A())),
            (m, ("rzx_45",), dict(qargs=(0, 1), parameters=[q])), (m, ("rzx_45",), dict(qargs=(1, 0), parameters=[q])), (m, ("rzx_45",), dict(qargs=(0, 1))),
            (m, ("rzx_45",), dict(parameters=[q])), (m, ("rzx_45",), dict(parameters=[math.pi / 6])), (m, ("rzx_45",), dict(parameters=A())),
            (ideal, (), dict(qargs=(0,), operation_class=RXGate, parameters=A())), (ideal, (), dict(qargs=(0,), operation_class=RXGate, parameters=[math.pi])),
            (ideal, (), dict(operation_class=RXGate, parameters=[math.pi])), (ideal, (), dict(operation_class=RXGate, parameters=A())),
            (ideal, ("rx",), dict(qargs=(0,), parameters=A())), (ideal, ("rx",), dict(qargs=(0,), parameters=[math.pi])),
            (ideal, ("rx",), dict(parameters=[math.pi])), (ideal, ("rx",), dict(parameters=A()))), 1):
            k.call(f"query {i}", lambda: t.instruction_supported(*a, **kw))
if __name__ == "__main__": main(units)
