"""Reach of one fix on the frozen suite, for one installation. For every item that runs on clean Qiskit: its fingerprint, the
changed lines that ran, and the changed functions that ran. Circuits of all units are built first and recorded apart.
    reach5.py --site SITE --items ITEMS.json --lines LINES.json --out OUT.json --part K/N
LINES.json: {file: {"lines": changed lines on this side, "near": those and their neighbours, which locate the functions}}"""
import argparse, gc, importlib, json, os, sys, time, types, warnings
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
for x in ("site", "items", "lines", "out", "part"): ap.add_argument("--" + x, required=True)
ap.add_argument("--hook-c3sx", type=int, default=0)
a = ap.parse_args()
import qiskit
site = os.path.abspath(a.site) + os.sep
assert os.path.abspath(qiskit.__file__).startswith(site), qiskit.__file__
import r5.compat  # noqa
from obsaware.oracles import fingerprint
from r5 import items5 as I
want = {f: {k: set(v) for k, v in d.items()} for f, d in json.load(open(a.lines)).items()}
for f in want: importlib.import_module(f[:-3].replace("/", ".").removesuffix(".__init__"))
import qiskit.transpiler.passes  # noqa  (all passes, so that every function object exists)
rel = lambda c: c.co_filename[len(site):] if c.co_filename.startswith(site) else None
codes, seen = [], set()
def walk(c, path):
    if id(c) in seen: return
    seen.add(id(c)); f = rel(c)
    if f not in want: return
    ls = {l for *_, l in c.co_lines() if l}
    if ls and any(min(ls) <= x <= max(ls) for x in want[f]["near"]): codes.append(c)
    for k in c.co_consts:
        if isinstance(k, types.CodeType): walk(k, path)
for o in gc.get_objects():
    if isinstance(o, types.FunctionType): walk(o.__code__, ())
in_func = {f: {l for c in codes if rel(c) == f for *_, l in c.co_lines() if l} for f in want}
mon = sys.monitoring; mon.use_tool_id(3, "reach"); L, S = mon.events.LINE, mon.events.PY_START
hit, fun = set(), set()
def on_line(c, l):
    f = rel(c)
    if l in want[f]["lines"]: hit.add(f"{f}:{l}")
    return mon.DISABLE
def on_start(c, off): fun.add(f"{rel(c)}:{c.co_qualname}"); return mon.DISABLE
mon.register_callback(3, L, on_line); mon.register_callback(3, S, on_start)
for c in codes: mon.set_local_events(3, c, L | S)
if a.hook_c3sx:      # the fix adds a decorator that gives C3SXGate its own __array__: count matrix requests on that class
    from qiskit.circuit.library import C3SXGate
    def _arr(self, *x, _f=C3SXGate.__array__, **kw):
        hit.add("class:C3SXGate.__array__"); fun.add("class:C3SXGate.__array__"); return _f(self, *x, **kw)
    C3SXGate.__array__ = _arr
k, n = map(int, a.part.split("/")); items = json.load(open(a.items))[k::n]
for it in items:
    for u in (it.split("|")[1:2] + (it.split("|")[2:3] if it.startswith("RX") else [])): I._unit(u)
    p = it.split("|")
    if p[0] == "PX" and p[3] == "low":            # lowering only prepares the input of the pass
        try: I.lowered(I._unit(p[1]))
        except BaseException as e:
            if isinstance(e, KeyboardInterrupt): raise
build = {"lines": sorted(hit), "functions": sorted(fun)}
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
for j, it in enumerate(items):
    if it in done: continue
    open(CUR, "w").write(it)
    hit.clear(); fun.clear(); mon.restart_events()
    try:
        r = I.run_item(it)[2]; h, g = sorted(hit), sorted(fun)
        try: r = fingerprint(r)
        except Exception as e: r = "unfingerprintable:" + type(e).__name__
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        h, g = sorted(hit), sorted(fun); r = f"crash {type(e).__name__}: {str(e)[:120]}"
    out[it] = [r, h, g]; log.write(json.dumps([it, out[it]]) + "\n"); log.flush()
open(CUR, "w").write("")
json.dump({"qiskit": qiskit.__version__, "traced_functions": sorted({f"{rel(c)}:{c.co_qualname}" for c in codes}),
           "changed_lines": {f: sorted(d["lines"]) for f, d in want.items()}, "changed_lines_in_functions": {f: sorted(d["lines"] & in_func[f]) for f, d in want.items()},
           "building": build, "killed": [i for i, r in out.items() if r is None], "items": {i: r for i, r in out.items() if r is not None}}, open(a.out, "w"))
print(a.out, len(out), "items", round(time.time() - t), "s")
