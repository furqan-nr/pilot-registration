"""baserun in small parts: 12 parts, two at a time, a killed part is repeated alone."""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from reach_common import *
N = 12
def part(v, k):
    o = P / f"runs/p_{v}_{k}.json"
    if o.exists(): return True
    for _ in range(8):
      r = subprocess.run([str(P / "v" / v / "bin/python"), "reach5.py", "--site", str(pk(v)), "--items", f"runs/items_{v}.json", "--lines", f"runs/lines_{v}.json", "--out", str(o), "--part", f"{k}/{N}"], cwd=P, env=env(pk(v)), capture_output=True, text=True)
      if r.returncode == 0: break
    print(v, k, r.returncode, r.stdout[-120:].strip(), r.stderr[-200:].strip(), flush=True); return r.returncode == 0
for v in sys.argv[1:]:
    with ThreadPoolExecutor(2) as ex: ok = list(ex.map(lambda k: part(v, k), range(N)))
    for k in range(N):
        if not ok[k]: ok[k] = part(v, k)
    if all(ok):
        D = [json.load(open(P / f"runs/p_{v}_{k}.json")) for k in range(N)]
        for h in (0, 1):
            m = dict(D[0]); m["items"] = {i: r for d in D[h::2] for i, r in d["items"].items()}; m["killed"] = [i for d in D for i in d.get("killed", [])]; m["building"] = {x: sorted({y for d in D for y in d["building"][x]}) for x in ("lines", "functions")}
            json.dump(m, open(P / f"runs/clean_{v}_{h}.json", "w"))
    print(v, "ALL" if all(ok) else "FAILED PARTS", flush=True)
