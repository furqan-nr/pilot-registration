#!/usr/bin/env python3
"""Post hoc, not part of the count: fault 14304 again, with its three tests in the order in which pytest runs them. Same runs and same rule as the main
control, without performance and determinism.     python3 order_14304.py"""
import json, os, subprocess
from common import CTRL, env_of, python_of
from run_control import worker
os.environ["CONTROL_NO_PERF"] = "1"; F, N = "14304", "14304_test_order"; d = CTRL / "work/runs" / N; d.mkdir(parents=True, exist_ok=True)
jobs = [("ref", "clean", [])] + [(f"{s}{i}", s, [d / "ref.pkl"]) for i in range(3) for s in ("clean", "faulty")]
for name, side, extra in jobs:
    if not (d / f"{name}.pkl").exists(): print(name, worker(F, side, ["judge", N, d / f"{name}.pkl", *extra], limit=3600), flush=True)
subprocess.run([python_of(F), str(CTRL / "digest.py"), str(d)], env=env_of(F, "clean", [CTRL]), check=True, cwd=CTRL / "work")
R = {n: json.loads((d / f"{n}.json").read_text()) for n, _, _ in jobs}; out = {"hits": [], "calls": {}}
for k in [x["key"] for x in R["ref"]["rows"]]:
    for c in R["clean0"]["verdicts"].get(k, {}):
        a, b = [R[f"clean{i}"]["verdicts"][k][c] for i in range(3)], [(R[f"faulty{i}"]["verdicts"].get(k) or {}).get(c, ["none", ""]) for i in range(3)]
        if {x[0] for x in a} == {"silent"} and {x[0] for x in b} == {"alarm"}: out["hits"].append([k, c, b[0][1]])
    p = [next(x["plain"] for x in R[n]["rows"] if x["key"] == k) for n in ("clean0", "faulty0")]; out["calls"][k] = "differs" if p[0] != p[1] else "same"
(CTRL / "order_14304.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
