"""Fault 14186, Qiskit 2.1.2. Input of test/python/transpiler/test_preset_passmanagers.py at the fix commit 2504bde2f:
TestGeneratePresetPassManagers::test_preserves_circuit_metadata, the 16 rows that trigger (layout method sabre).
Removed: the expected name and metadata."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import itertools
from kit import main
def units(k):
    from qiskit import QuantumCircuit
    from qiskit.circuit import Parameter
    from qiskit.circuit.library import CXGate, IGate, PhaseGate, SXGate
    from qiskit.transpiler import CouplingMap, Target, generate_preset_pass_manager
    rows = list(itertools.product([0, 1, 2, 3], ["default", "dense", "sabre"], ["default", "sabre"], ["default", "translator"]))
    for i, (lv, lay, rout, tr) in enumerate(rows, 1):
        if lay != "sabre": continue
        with k.unit(f"row{i:02d}_level{lv}_{rout}_{tr}", "TestGeneratePresetPassManagers::test_preserves_circuit_metadata"):
            qc = QuantumCircuit(4, metadata={"experiment_id": "1234", "execution_number": 4}, name="my circuit"); qc.h(0); qc.cx(0, 3)
            n = 10; target = Target(n)
            for inst in (IGate(), PhaseGate(Parameter("t")), SXGate()): target.add_instruction(inst, {(q,): None for q in range(n)})
            target.add_instruction(CXGate(), {pair: None for pair in CouplingMap.from_line(n)})
            pm = generate_preset_pass_manager(optimization_level=lv, target=target, seed_transpiler=42, layout_method=lay, routing_method=rout, translation_method=tr)
            res = k.call("pm.run", lambda: pm.run(qc), inp=qc, compile=True, basis=["id", "p", "sx", "cx"], cmap=CouplingMap.from_line(n))
            k.see("metadata and name", [res.metadata, res.name])
if __name__ == "__main__": main(units)
