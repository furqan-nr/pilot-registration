"""Fault 16362 (Rust), Qiskit 2.5.2. Input of test/python/dagcircuit/test_dagcircuit.py and test/python/transpiler/test_basic_swap.py at the fix commit
5eaacce9f: TestDagLayers::test_serial_layers_do_not_copy_global_phase, test_layers_do_not_copy_global_phase, TestBasicSwap::test_preserves_global_phase,
test_preserves_global_phase_when_swaps_inserted. Removed: the expected phases and the expected number of swaps."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import math
from kit import main
def units(k):
    from qiskit import QuantumCircuit, QuantumRegister
    from qiskit.converters import circuit_to_dag
    from qiskit.transpiler import CouplingMap
    from qiskit.transpiler.passes import BasicSwap
    for name in ("serial_layers", "layers"):
        with k.unit(name, f"TestDagLayers::test_{name}_do_not_copy_global_phase"):
            qc = QuantumCircuit(2, global_phase=math.pi / 7); qc.h(0); qc.cx(0, 1); dag = circuit_to_dag(qc)
            ls = k.call(name, lambda: list(getattr(dag, name)()))
            k.see("phases", [dag.global_phase, len(ls)] + [l["graph"].global_phase for l in ls])
    for name, gates in (("no_swap", "h01"), ("swap", "02")):
        with k.unit(f"basic_swap_{name}", "TestBasicSwap::test_preserves_global_phase" + ("_when_swaps_inserted" if name == "swap" else "")):
            qr = QuantumRegister(3, "q"); qc = QuantumCircuit(qr); qc.global_phase = 0.5
            if name == "swap": qc.cx(qr[0], qr[2])
            else: qc.h(qr[0]); qc.cx(qr[0], qr[1]); qc.cx(qr[1], qr[2])
            dag = circuit_to_dag(qc); pass_ = BasicSwap(CouplingMap.from_line(3))
            after = k.call("pass.run", lambda: pass_.run(dag), inp=qc, compile=True, cmap=CouplingMap.from_line(3))
            k.see("phase and swaps", [after.global_phase, after.count_ops().get("swap", 0)])
if __name__ == "__main__": main(units)
