#!/usr/bin/env python3
"""Runs inside the installation under test (RULES.md section 5).
    worker.py judge FAULT OUT.pkl [REF.pkl]    one run: records every call, applies the checks. Without REF it is the reference run
    worker.py det   FAULT OUT.json N           fingerprints of N passes over all units in this process (one hash seed)
    worker.py s1    FAULT OUT.json RUN.pkl REF.pkl    side reading S1: the checks on stored circuits, run in the clean installation"""
import hashlib, importlib.util, json, math, os, pickle, re, sys, time, warnings
warnings.filterwarnings("ignore")
import kit
from common import CART, CTRL, QD, site_of
sys.path[:0] = [str(CART / "cart/src"), str(CART / "obsaware/src")]
sys.path.append(str(QD))
import numpy as np, qiskit
from qiskit import QuantumCircuit
from cart.oracles.semantic import _structural_valid, check_semantic
from cart.oracles.quality import QualityThresholds, evaluate_quality
from cart.oracles.performance import screen_performance
from cart.oracles.performance_stage2 import confirm_performance
from cart.oracles.contract_differ import check_contracts
from cart.oracles.metamorphic import check_permutation_consistency
from cart.oracles.global_phase import check_global_phase
from obsaware.oracles import contract_v2, fingerprint, state_probe
TH = QualityThresholds.load()

def load(fid):
    s = importlib.util.spec_from_file_location("inp", CTRL / f"inputs/{fid}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m.units

def as_circuit(x, make=False):
    """Circuit form of a result. make=True also turns a matrix or a gate (an input) into a circuit."""
    if isinstance(x, QuantumCircuit): return x
    if type(x).__name__ == "DAGCircuit":
        from qiskit.converters import dag_to_circuit
        return dag_to_circuit(x)
    if isinstance(x, np.ndarray) and x.ndim == 2 and make:
        from qiskit.circuit.library import UnitaryGate
        n = int(math.log2(x.shape[0])); qc = QuantumCircuit(n); qc.append(UnitaryGate(x), range(n)); return qc
    return None

def bound(qc, bind): return qc.assign_parameters({p: bind[p.name] for p in qc.parameters if p.name in bind}) if bind and qc.parameters else qc

def tidy(x):
    """Plain, comparable form of a result (side reading S4 only)."""
    c = None
    try: c = as_circuit(x)
    except Exception as e: return f"unconvertible {type(e).__name__}"
    if c is not None:
        from qdiscover.fingerprint import fingerprint as fp
        f = fp(c).to_json(); return {"parts": f["parts"], "failed": sorted(f["failed"]), "name": re.sub(r"circuit-\d+(-\d+)?", "circuit-N", str(c.name)), "metadata": str(c.metadata)}
    if isinstance(x, np.ndarray): return ["array", x.shape, hashlib.sha256((np.round(x, 9) + 0.0).tobytes()).hexdigest()[:16]]
    if hasattr(x, "definition") and hasattr(x, "name"): return ["gate", type(x).__name__, x.name, x.num_qubits, tidy(x.definition) if x.definition is not None else None]
    if type(x).__name__ == "AnnotatedOperation": return ["annotated", x.base_op.name, str(x.modifiers)]
    if isinstance(x, list) and x and isinstance(x[0], dict) and "graph" in x[0]: return [tidy(d["graph"]) for d in x]
    return re.sub(r" at 0x[0-9a-f]+", "", repr(x))

def guard(fn):
    try: return fn()
    except Exception as e: return ("na", f"check raised {type(e).__name__}: {str(e)[:160]}")

def judge(inp, out, clean_out, compile_, basis, cmap):
    """Verdict of every check on one result: ("alarm"|"silent"|"na", detail)."""
    v = {}; A = lambda bad, d="": ("alarm" if bad else "silent", str(d)[:300])
    if inp is None: noref = ("na", "the call has no input that its result must equal")
    elif out is None: noref = ("na", "the result is not a circuit")
    else: noref = None
    if noref:
        for c in ("exact", "structural", "contract", "contract_v2", "mr1", "global_phase", "probe", "S2_structural_always"): v[c] = noref
    else:
        try: s = check_semantic(inp, out, coupling_map=cmap, basis_gates=basis); err = None
        except Exception as e: s, err = None, ("na", f"check raised {type(e).__name__}: {str(e)[:160]}")
        if err: v["exact"] = v["structural"] = err
        elif s.strength == "exact": v["exact"], v["structural"] = A(s.equivalent is False), ("na", "the released code uses the exact tier here")
        else:
            v["exact"] = ("na", s.details["reason"])
            v["structural"] = A(s.details["structural_ok"] is False, s.details) if basis or cmap else ("na", "the call gives no basis and no coupling map")
        has = getattr(out, "layout", None) is not None; nol = ("na", "no layout is recorded")
        v["contract"] = guard(lambda: (lambda x: A(x, [(y.kind, y.detail) for y in x]))(check_contracts(inp, out))) if has else nol
        def c2(): r = contract_v2(inp, out); return ("na", "not assessable") if r.holds is None else A(r.holds is False, r.violations)
        v["contract_v2"] = guard(c2) if has else nol
        def mr(): r = check_permutation_consistency(inp, out); return ("na", r.detail.get("reason")) if r.holds is None else A(r.holds is False, r.detail)
        v["mr1"] = guard(mr) if has else nol
        def gp(): r = check_global_phase(inp, out); return ("na", r.details.get("reason") or r.details.get("note")) if r.equivalent is None else A(r.equivalent is False, r.global_phase_delta)
        v["global_phase"] = guard(gp)
        def pr(): r = state_probe(inp, out, k=2); return A(r.record_ok is False or r.phase_ok is False, (r.record_ok, r.phase_ok, r.phase_delta)) if r.assessable else ("na", r.details.get("reason"))
        v["probe"] = guard(pr)
        v["S2_structural_always"] = guard(lambda: (lambda r: A(not r[0], r[1]))(_structural_valid(out, cmap, basis))) if basis or cmap else ("na", "the call gives no basis and no coupling map")
    if out is None: v["quality"] = ("na", "the result is not a circuit")
    elif clean_out is None: v["quality"] = ("na", "no clean result")
    else: v["quality"] = guard(lambda: (lambda q: A(q.is_regression, dict(rule=q.rule_fired, twoq=(q.baseline_2q, q.candidate_2q), depth=(q.baseline_depth, q.candidate_depth))))(evaluate_quality(clean_out, out, TH)))
    return v

def key(c): return f"{c['unit']} | {c['label']}"

def times(units, n):
    t = {}
    for _ in range(n):
        k = kit.Kit(); units(k)
        for c in k.calls:
            if c["compile"] and not c["exc"]: t.setdefault(key(c), []).append(c["t"])
    return t

def rows_for_pickle(calls):
    rows = []
    for c in calls:
        r = {x: c[x] for x in ("unit", "test", "label", "exc", "frame", "compile", "basis", "cmap", "bind", "may_raise")}; r["key"] = key(c)
        conv = None
        try: r["out"] = as_circuit(c["out"]) if c["exc"] is None else None
        except Exception as e: r["out"], conv = None, f"{type(e).__name__}: {e}"[:200]
        if r["out"] is None and c["inp"] is not None and isinstance(c["out"], np.ndarray): r["out"] = as_circuit(c["out"], make=True)
        r["convert_error"] = conv; r["inp"] = as_circuit(c["inp"], make=True) if c["inp"] is not None else None
        r["plain"] = tidy(c["out"]) if c["exc"] is None else "raised " + c["exc"].split(":")[0]
        rows.append(r)
    return rows

def main():
    mode, fid, out = sys.argv[1:4]
    if mode != "s1": units = load(fid)
    where = os.path.dirname(os.path.dirname(qiskit.__file__))
    if mode == "det":
        n, res = int(sys.argv[4]), {}
        for _ in range(n):
            k = kit.Kit(); units(k)
            for c in k.calls:
                if c["exc"]: res.setdefault(key(c), []).append("raised " + c["exc"].split(":")[0]); continue
                try: q = as_circuit(c["out"])
                except Exception: q = None
                if q is None: continue
                try: f = fingerprint(q)
                except Exception as e: f = f"unreadable {type(e).__name__}"
                res.setdefault(key(c), []).append(f)
        json.dump({"site": where, "hashseed": os.environ["PYTHONHASHSEED"], "fp": res}, open(out, "w")); return
    ref = pickle.load(open(sys.argv[-1], "rb")) if (mode == "judge" and len(sys.argv) > 4) or mode == "s1" else None
    refq = {r["key"]: r["out"] for r in ref["rows"]} if ref else {}
    if mode == "s1":
        run = pickle.load(open(sys.argv[4], "rb")); res = {}
        for r in run["rows"]:
            if r["inp"] is None and r["out"] is None: continue
            i, o = r["inp"], r["out"]
            try: i, o = (bound(i, r["bind"]) if i is not None else None), (bound(o, r["bind"]) if o is not None else None)
            except Exception: pass
            res[r["key"]] = judge(i, o, refq.get(r["key"]), r["compile"], r["basis"], r["cmap"])
        json.dump({"site": where, "verdicts": res}, open(out, "w")); return
    t0 = time.process_time(); k = kit.Kit(); units(k); cpu = time.process_time() - t0
    rows = rows_for_pickle(k.calls)
    blob = pickle.dumps(rows)                      # taken before any check touches the objects
    verd = {}
    for r in rows:
        if r["exc"]: continue
        i, o = r["inp"], r["out"]
        try: i, o = (bound(i, r["bind"]) if i is not None else None), (bound(o, r["bind"]) if o is not None else None)
        except Exception as e: r["bind_error"] = f"{type(e).__name__}: {e}"[:200]
        verd[r["key"]] = judge(i, o, refq.get(r["key"]), r["compile"], r["basis"], r["cmap"])
        if r["convert_error"]: verd[r["key"]]["note"] = ("na", "result could not be converted: " + r["convert_error"])
    perf = {}
    if os.environ.get("CONTROL_NO_PERF"): t = {}            # only for the post hoc run of 14304 in another order
    elif ref is None: t = times(units, 7)
    else:
        t = times(units, 3); sus = [x for x in t if x in ref["times"] and screen_performance(ref["times"][x][:3], t[x]).suspected_regression]
        if sus:
            for x, y in times(units, 4).items(): t.setdefault(x, []).extend(y)
        for x in t:
            if x not in ref["times"]: continue
            s1 = screen_performance(ref["times"][x][:3], t[x][:3]); s2 = confirm_performance(ref["times"][x], t[x]) if x in sus else None
            perf[x] = ("alarm" if s2 and s2.suspected_regression else "silent", dict(stage1=round(s1.slowdown_ratio, 3), stage2=round(s2.slowdown_ratio, 3) if s2 else None, median_ms=[round(1000 * s1.median_baseline_s, 3), round(1000 * s1.median_candidate_s, 3)]))
    pickle.dump({"site": where, "cpu": cpu, "rows": pickle.loads(blob), "verdicts": verd, "times": t, "perf": perf}, open(out, "wb"))

if __name__ == "__main__": main()
