"""Rich digest: everything that a caller could see in a value, without addresses and without automatic counters. Types it cannot
look into are listed in OPAQUE, so that blind spots are known."""
import collections, hashlib, re
import numpy as np
from qiskit.circuit import Bit, Instruction, Operation, Parameter, ParameterExpression, QuantumCircuit, Register
from qiskit.dagcircuit import DAGCircuit
from qiskit.dagcircuit.dagnode import DAGNode, DAGOpNode
from qiskit.transpiler import CouplingMap, Layout, Target
OPAQUE = collections.Counter()
AUTO = re.compile(r"(circuit|q|c|qr|cr|reg|anc|ancilla)-?\d+(-\d+)*$"); ADDR = re.compile(r"0x[0-9a-f]+")
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
def get(o, n):
    try: return getattr(o, n, None)
    except Exception as e: return "raises " + type(e).__name__
def rd(o, d=0):
    if o is None or isinstance(o, (bool, int)): return repr(o)
    if isinstance(o, str): return "'" + re.sub(r"-\d+(-\d+)*$", "-#", AUTO.sub(r"\1#", o)) + "'"      # Qiskit adds a process-wide counter to copied names
    if isinstance(o, (float, complex, np.number)):
        z = complex(o); return repr((round(z.real, 10) + 0.0, round(z.imag, 10) + 0.0))
    if isinstance(o, np.ndarray): return f"nd{o.shape}" + (rd(o.tolist(), d) if o.dtype == object else sha((np.round(o.astype(complex), 10) + 0.0).tobytes().hex()))
    if isinstance(o, type) or callable(o) and hasattr(o, "__qualname__"): return "fn " + o.__qualname__
    if isinstance(o, ParameterExpression): return "P(" + ADDR.sub("", str(o)) + ")"
    if isinstance(o, Bit): return "bit " + re.sub(r"'(q|c|qr|cr|reg|anc|ancilla)\d+'", r"'\1#'", ADDR.sub("", repr(o)))
    if isinstance(o, Register): return f"{type(o).__name__}[{o.size},{rd(o.name)}]"
    if d > 7: return "deep " + type(o).__name__
    n = d + 1
    if isinstance(o, Layout): return "Layout(" + ",".join(f"{p}:{rd(b, n)}" for p, b in sorted(o.get_physical_bits().items())) + "|" + ",".join(sorted(rd(r, n) for r in o.get_registers())) + ")"
    if isinstance(o, CouplingMap): return "CM" + str(sorted(tuple(e) for e in o.get_edges())) + str(o.size())
    if isinstance(o, Target): return f"Target{o.num_qubits}{sorted(map(str, o.operation_names))}"
    if isinstance(o, DAGOpNode): return "N(" + rd(o.op, n) + rd(list(o.qargs), n) + rd(list(o.cargs), n) + ")"
    if isinstance(o, DAGNode): return type(o).__name__
    if isinstance(o, (QuantumCircuit, DAGCircuit)):
        q, c = {b: i for i, b in enumerate(o.qubits)}, {b: i for i, b in enumerate(o.clbits)}
        if isinstance(o, DAGCircuit): ops = [(x.op, x.qargs, x.cargs) for x in o.topological_op_nodes()]
        else: ops = [(x.operation, x.qubits, x.clbits) for x in o.data]
        regs = [o.qregs, o.cregs]; regs = [list(r.values()) if isinstance(r, dict) else list(r) for r in regs]
        s = [type(o).__name__, rd(o.name, n), rd(o.metadata, n), rd(o.global_phase, n), str(len(q)), str(len(c)), rd(regs, n)]
        s += [rd(get(o, k), n) for k in ("_duration", "_unit", "num_stretches", "num_vars", "_op_start_times", "_layout")]
        s += [rd(op, n) + str([q[b] for b in qa]) + str([c[b] for b in ca]) for op, qa, ca in ops]
        return "|".join(s)
    if isinstance(o, (Instruction, Operation)):
        s = [type(o).__name__, rd(o.name, n), rd(list(get(o, "params") or []), n), rd(get(o, "label"), n), str(o.num_qubits), str(o.num_clbits)]
        s += [rd(get(o, k), n) for k in ("_duration", "_unit", "_condition", "condition", "ctrl_state", "base_op", "modifiers", "_definition")]
        if type(o).__name__ in ("Delay", "BoxOp"): s += [rd(get(o, "duration"), n), rd(get(o, "unit"), n)]
        if type(o).__name__ == "Commuting2qBlock": s += [rd(o.node_block, n), rd(list(o.qubits), n)]
        return "I(" + ",".join(s) + ")"
    if isinstance(o, dict) or hasattr(o, "items") and callable(o.items): return "{" + ",".join(sorted(rd(k, n) + ":" + rd(v, n) for k, v in o.items())) + "}"
    if isinstance(o, (set, frozenset)): return "s(" + ",".join(sorted(rd(x, n) for x in o)) + ")"
    if isinstance(o, (list, tuple)): return "(" + ",".join(rd(x, n) for x in o) + ")"
    v = getattr(o, "__dict__", None)
    if v: return type(o).__name__ + "{" + ",".join(sorted(k + ":" + rd(x, n) for k, x in v.items() if k not in ("_hash", "requires", "preserves"))) + "}"
    OPAQUE[type(o).__name__] += 1
    return "opaque " + type(o).__name__
