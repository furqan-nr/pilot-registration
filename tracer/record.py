"""Run the 116 units on one Qiskit site and record, per unit:
  passes   digest of the circuit and layout after every transpiler pass (the pass boundary)
  final    the frozen fingerprint of the compiled circuit, or the crash
  calls    digests of inputs and results of chosen Python functions, in call order
  lines    lines of chosen Python files that ran, during compilation only
Circuits are built before recording starts, so construction is never counted.

    PYTHONPATH=<site>:<cart/src>:<obsaware/src> python record.py --out OUT.json [--watch FILE:QUALNAME ...] [--cover FILE ...]
"""
import argparse, functools, hashlib, importlib, json, os, sys, warnings
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--watch", nargs="*", default=[])
ap.add_argument("--cover", nargs="*", default=[])
ap.add_argument("--site", required=True)
ap.add_argument("--compile", type=int, default=1, help="0 builds the circuits and stops (baseline for Rust coverage)")
a = ap.parse_args()
import numpy as np
import qiskit
assert os.path.abspath(qiskit.__file__).startswith(os.path.abspath(a.site) + os.sep), qiskit.__file__
from qiskit import QuantumCircuit
from qiskit.converters import dag_to_circuit
from qiskit.dagcircuit import DAGCircuit
from cart.events.mutations import baseline_transpiler
from cart.labels.ground_truth import _base_config
from cart.manifest.circuits import build
from cart.manifest.static_manifest import enumerate_costhet_units
from obsaware.oracles import fingerprint


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def digest(o, depth=0):
    if o is None or isinstance(o, (bool, int, str)):
        return repr(o)
    if isinstance(o, (float, complex, np.number)):
        return repr(complex(round(complex(o).real, 10), round(complex(o).imag, 10)))
    if isinstance(o, np.ndarray):
        return f"nd{o.shape}{sha(np.round(o, 10).tobytes().hex())}" if o.dtype != object else digest(o.tolist(), depth)
    if isinstance(o, QuantumCircuit):
        return "qc" + fingerprint(o)[:16]
    if isinstance(o, DAGCircuit):
        return "dag" + fingerprint(dag_to_circuit(o, copy_operations=False))[:16]
    if depth > 3:
        return type(o).__name__
    if isinstance(o, dict) or hasattr(o, "items") and callable(o.items):
        return "{" + ",".join(sorted(f"{digest(k, depth+1)}:{digest(v, depth+1)}" for k, v in o.items())) + "}"
    if isinstance(o, (set, frozenset)):
        return "s(" + ",".join(sorted(digest(x, depth + 1) for x in o)) + ")"
    if isinstance(o, (list, tuple)):
        return type(o).__name__ + "(" + ",".join(digest(x, depth + 1) for x in o) + ")"
    if hasattr(o, "get_edges"):
        try:
            return "cm" + digest([tuple(e) for e in o.get_edges()], depth + 1)
        except Exception:
            pass
    d = getattr(o, "__dict__", None)
    if d:
        return type(o).__name__ + digest({k: v for k, v in d.items() if not callable(v)}, depth + 1)
    return type(o).__name__


calls, on = [], [False]


def watch(spec):
    mod, qual = spec.split(":")
    owner = importlib.import_module(mod)
    *path, name = qual.split(".")
    for p in path:
        owner = getattr(owner, p)
    raw = owner.__dict__[name]
    kind = type(raw) if isinstance(raw, (staticmethod, classmethod, property)) else None
    fn = raw.__func__ if kind in (staticmethod, classmethod) else raw.fget if kind is property else raw

    @functools.wraps(fn)
    def wrapped(*args, **kw):
        if not on[0]:
            return fn(*args, **kw)
        try:
            r = fn(*args, **kw)
        except BaseException as e:
            on[0] = False; calls.append([qual, "raise " + type(e).__name__ + sha(str(e))]); on[0] = True
            raise
        on[0] = False
        calls.append([qual, sha(digest(r) + digest([args, kw], 2))])   # result, and arguments after the call
        # Runs are deterministic, so the first call that differs had the same input in both versions.
        on[0] = True
        return r
    setattr(owner, name, kind(wrapped) if kind else wrapped)


for w in a.watch:
    watch(w)
lines = {f: set() for f in a.cover}
if a.cover:
    full = {os.path.realpath(os.path.join(a.site, f)): f for f in a.cover}
    mon = sys.monitoring
    mon.use_tool_id(3, "tracer")

    def on_line(code, line):
        f = full.get(code.co_filename) or full.get(os.path.realpath(code.co_filename))
        if f is None or not on[0]:
            return mon.DISABLE if f is None else None
        lines[f].add(line)
    mon.register_callback(3, mon.events.LINE, on_line)

units = enumerate_costhet_units()
qcs = [(u, build(u.circuit_family, u.n_qubits, seed=1234)) for u in units]
res = {}
if a.compile:
    if a.cover:
        mon.set_events(3, mon.events.LINE)
    for u, qc in qcs:
        seq, calls[:] = [], []

        def cb(**k):
            was, on[0] = on[0], False
            ps = k["property_set"]
            seq.append([type(k["pass_"]).__name__, sha(digest(k["dag"]) + "|" + ";".join(
                f"{n}={digest(ps[n])}" for n in ("layout", "final_layout", "virtual_permutation_layout")))])
            on[0] = was
        on[0] = True
        try:
            run = baseline_transpiler(_base_config(u))
            final = run(qc, callback=cb)
            on[0] = False
            final = fingerprint(final)
        except BaseException as e:
            on[0] = False
            final = f"crash {type(e).__name__}: {str(e)[:120]}"
        res[u.test_id] = {"passes": seq, "final": final, "calls": list(calls)}
json.dump({"qiskit": qiskit.__version__, "units": res, "lines": {f: sorted(s) for f, s in lines.items()}}, open(a.out, "w"))
print(len(res), "units", sum(len(r["passes"]) for r in res.values()), "pass boundaries", sum(len(r["calls"]) for r in res.values()), "calls")
