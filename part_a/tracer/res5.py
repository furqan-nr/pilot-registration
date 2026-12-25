"""Result of one pass only: digest of the returned circuit without its global phase, and the phase itself. res5.py ITEMS OUT PART FILE-CLASS"""
import json, math, os, sys, warnings; warnings.filterwarnings("ignore")
import r5.compat
from r5 import items5 as I
import rich; from rich import rd, sha
import qiskit.transpiler.passes as TP
itf, outf, part, name = sys.argv[1:5]; k, n = map(int, part.split("/")); its = json.load(open(itf))[k::n]; done = {}
if os.path.exists(outf):
    for l in open(outf):
        try: x = json.loads(l); done[x[0]] = 1
        except ValueError: pass
cls = getattr(TP, name); o = cls.run; rec = []
def run(self, dag):
    try: r = o(self, dag)
    except BaseException as e: rec.append(["raise " + type(e).__name__ + str(e)[:80], None]); raise
    p = r.global_phase; s = rd(r)
    try: q = float(p)
    except Exception: q = str(p)
    rec.append([sha(s.replace(rd(p, 1), "PHASE", 1)), q]); return r
cls.run = run
log = open(outf, "a")
for it in its:
    if it in done: continue
    rec.clear(); err = None
    try: I.run_item(it)
    except BaseException as e: err = type(e).__name__
    log.write(json.dumps([it, [list(x) for x in rec], err]) + "\n"); log.flush()
