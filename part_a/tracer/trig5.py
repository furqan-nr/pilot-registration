"""Trigger for Python fixes. Runs chosen items on one installation and records every call of the changed functions: the result (or the
error) and the state of the arguments after the call, as one rich digest. Also the changed lines of this side that ran.
Runs are deterministic, so up to the first call that differs both versions had the same input.
    trig5.py --site SITE --items FILE --lines LINES.json --out OUT.json --part K/N [--hook-c3sx 1] [--scripts 1: items are script files]"""
import argparse, gc, importlib, json, os, runpy, sys, time, types, warnings
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
for x in ("site", "items", "lines", "out", "part"): ap.add_argument("--" + x, required=True)
ap.add_argument("--hook-c3sx", type=int, default=0); ap.add_argument("--scripts", type=int, default=0); a = ap.parse_args()
import qiskit
site = os.path.abspath(a.site) + os.sep
assert os.path.abspath(qiskit.__file__).startswith(site), qiskit.__file__
import r5.compat  # noqa
from obsaware.oracles import fingerprint
from r5 import items5 as I
import rich; from rich import rd, sha
want = {f: {k: set(v) for k, v in d.items()} for f, d in json.load(open(a.lines)).items()}
for f in want: importlib.import_module(f[:-3].replace("/", ".").removesuffix(".__init__"))
import qiskit.transpiler.passes  # noqa
rel = lambda c: c.co_filename[len(site):] if c.co_filename.startswith(site) else None
codes, seen = {}, set()
def walk(c, top):
    if id(c) in seen: return
    seen.add(id(c)); f = rel(c)
    if f not in want: return
    ls = {l for *_, l in c.co_lines() if l}
    if ls and any(min(ls) <= x <= max(ls) for x in want[f]["near"]): codes[c] = top and any(min(ls) <= x <= max(ls) for x in want[f].get("watch", want[f]["near"]))
    for k in c.co_consts:
        if isinstance(k, types.CodeType): walk(k, False)
for o in gc.get_objects():
    if isinstance(o, types.FunctionType): walk(o.__code__, True)
mon = sys.monitoring; mon.use_tool_id(3, "trig"); ev = mon.events
hit, calls, stack, busy, errs = set(), [], [], [False], {}
def args_of(fr, c):
    n = c.co_argcount + c.co_kwonlyargcount; fl = c.co_flags; n += bool(fl & 4) + bool(fl & 8)
    return {k: fr.f_locals.get(k) for k in c.co_varnames[:n]}
def start(c, off):
    if busy[0] or not codes.get(c): return
    stack.append((c, args_of(sys._getframe(1), c)))
def finish(c, val, err):
    if busy[0] or not stack or stack[-1][0] is not c: return
    _, ar = stack.pop(); busy[0] = True
    try:
        r = ("raise " + type(val).__name__ + rd(str(val))) if err else rd(val)
        calls.append((c.co_qualname, sha(r), sha(rd(ar)), r[:300] if a.scripts else ""))
    except Exception as e: calls.append((c.co_qualname, "RECORDER-ERROR " + type(e).__name__ + str(e)[:80], "", "")); errs[type(e).__name__ + str(e)[:80]] = errs.get(type(e).__name__ + str(e)[:80], 0) + 1
    finally: busy[0] = False
def on_line(c, l):
    if busy[0]: return
    f = rel(c)
    if l in want[f]["lines"]: hit.add(f"{f}:{l}")
mon.register_callback(3, ev.LINE, on_line); mon.register_callback(3, ev.PY_START, start)
mon.register_callback(3, ev.PY_RETURN, lambda c, o, v: finish(c, v, False))
mon.register_callback(3, ev.PY_UNWIND, lambda c, o, e: finish(c, e, True) if c in codes else None)
for c in codes: mon.set_local_events(3, c, ev.LINE | ev.PY_START | ev.PY_RETURN)
mon.set_events(3, ev.PY_UNWIND)
if a.hook_c3sx:
    from qiskit.circuit.library import C3SXGate
    from qiskit.circuit import Gate
    def wrap(cls, name):
        g = getattr(cls, name)
        def w(self, *x, **kw):
            if busy[0]: return g(self, *x, **kw)
            try: r = g(self, *x, **kw)
            except BaseException as e: calls.append((f"C3SXGate.{name}", sha("raise " + type(e).__name__ + str(e)), "", str(e)[:200])); raise
            hit.add("class:C3SXGate.__array__"); calls.append((f"C3SXGate.{name}", sha(rd(r)), "", "")); return r
        setattr(cls, name, w)
    if "clean" in a.out or hasattr(C3SXGate, "__array__"): wrap(C3SXGate, "__array__")
    wrap(C3SXGate, "to_matrix")
k, n = map(int, a.part.split("/")); its = json.load(open(a.items))[k::n]
if not a.scripts:
    for it in its:
        for u in (it.split("|")[1:2] + (it.split("|")[2:3] if it.startswith("RX") else [])): I._unit(u)
        p = it.split("|")
        if p[0] == "PX" and p[3] == "low":            # lowering only prepares the input of the pass
            try: I.lowered(I._unit(p[1]))
            except BaseException as e:
                if isinstance(e, KeyboardInterrupt): raise
PART = a.out + ".part"; CUR = a.out + ".cur"; done = {}
if os.path.exists(PART):
    for l in open(PART):
        try: x = json.loads(l); done[x[0]] = x[1]
        except ValueError: pass
if os.path.exists(CUR):
    c = open(CUR).read()
    if c and c not in done: done[c] = None; open(PART, "a").write(json.dumps([c, None]) + "\n")      # this item killed the process
log = open(PART, "a")
out, t = dict(done), time.time()
for it in its:
    if it in done: continue
    open(CUR, "w").write(it)
    hit.clear(); calls.clear(); stack.clear()
    try:
        if a.scripts: runpy.run_path(it, run_name="__main__"); r = "ran"
        else:
            r = I.run_item(it)[2]; busy[0] = True
            try: r = fingerprint(r)
            except Exception as e: r = "unfingerprintable:" + type(e).__name__
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        r = f"crash {type(e).__name__}: {str(e)[:120]}"
    busy[0] = False
    out[it] = {"final": r, "lines": sorted(hit), "n": len(calls), "calls": [list(c) for c in calls] if a.scripts else [sha(repr(c[:3])) for c in calls], "names": sorted({c[0] for c in calls})}
    log.write(json.dumps([it, out[it]]) + "\n"); log.flush()
open(CUR, "w").write(""); killed = [i for i, r in out.items() if r is None]; out = {i: r for i, r in out.items() if r is not None}
json.dump({"killed": killed, "items": out, "opaque": dict(rich.OPAQUE), "recorder_errors": errs, "watched": sorted(f"{rel(c)}:{c.co_qualname}" for c, x in codes.items() if x)}, open(a.out, "w"))
print(a.out, len(out), "items", sum(x["n"] for x in out.values()), "calls", round(time.time() - t), "s, opaque", dict(rich.OPAQUE), "recorder errors", errs)
