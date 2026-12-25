"""Fault 14304, Qiskit 2.0.3. Input of test/python/transpiler/test_solovay_kitaev.py at the fix commit 6d4c92890:
TestSolovayKitaev::test_unitary_synthesis, test_plugin, test_multiple_plugins, in the order in which pytest runs them (by name).
Post hoc: this file is not part of the count. RULES.md section 2 fixed the order of the file, and pytest turned out to sort the tests of a class by name.
Removed: the allowed gate names. The basis given to each call is an option of the call and is kept."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from kit import main
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Operator
    from qiskit.transpiler import PassManager
    from qiskit.transpiler.passes import Collect1qRuns, ConsolidateBlocks, UnitarySynthesis
    from qiskit.transpiler.passes.synthesis import SolovayKitaevSynthesis
    T = "TestSolovayKitaev::"
    def unitary():
        qc = QuantumCircuit(1); qc.rx(0.8, 0); return Operator(qc).data
    with k.unit("multiple_plugins", T + "test_multiple_plugins"):
        u = unitary(); plugin = SolovayKitaevSynthesis()
        for i, b in enumerate((["h", "t", "tdg"], ["h", "s", "sdg"], ["h", "t", "tdg"]), 1):
            k.call(f"plugin.run {i} {','.join(b)}", lambda: plugin.run(u, basis_gates=b), inp=u, compile=True, basis=b)
    with k.unit("plugin", T + "test_plugin"):
        u = unitary(); plugin = SolovayKitaevSynthesis()
        k.call("plugin.run h,s", lambda: plugin.run(u, basis_gates=["h", "s"]), inp=u, compile=True, basis=["h", "s"])
    with k.unit("unitary_synthesis", T + "test_unitary_synthesis"):
        qc = QuantumCircuit(2); qc.rx(0.8, 0); qc.cx(0, 1); qc.x(1)
        pm = PassManager([Collect1qRuns(), ConsolidateBlocks(), UnitarySynthesis(["h", "s"], method="sk")])
        k.call("pm.run", lambda: pm.run(qc), inp=qc, compile=True, basis=["h", "s"])
if __name__ == "__main__": main(units)
