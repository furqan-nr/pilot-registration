"""Trigger for Python faults: clean, null (a second clean installation through the fault machinery) and fault, on the items whose changed
function ran in the clean base run. trigger.py FID..."""
import json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, "/work/tracer"); from faultinfo import changed_in_tree, innermost, py_functions
from reach_common import *
def nullsite(v):
    s = P / "sites" / f"null_{v}"
    if not s.exists():
        s.mkdir(parents=True); subprocess.run(["cp", "-rs", str(pk(v) / "qiskit"), str(s / "qiskit")], check=True)
        for d in pk(v).glob("qiskit-*.dist-info"): os.symlink(d, s / d.name)
        for f in json.loads((P / f"runs/lines_{v}.json").read_text()): (s / f).unlink(); shutil.copy(pk(v) / f, s / f)
    return s
for fid in [x for x in sys.argv[1:] if x != "--resume"]:
    v = next(b for b, x in BASES.items() if fid in x); live, ref = items(v); M = {}
    for k in range(2): M.update(json.load(open(P / f"runs/clean_{v}_{k}.json"))["items"])
    ch = {f: s for f, s in changed_in_tree(R / f"builds/patches/r5/{fid}.diff", pk(v), P / "tmp" / fid).items() if f.startswith("qiskit/")}
    live_all, live = live, [i for i in live if i in M]
    mine = lambda x: x.startswith("class:") if fid == "12742" else (x.split(":")[0] in ch and not x.startswith("class:"))
    fn = [i for i in live if any(mine(x) for x in M[i][2])]; ln = [i for i in live if any(mine(x) for x in M[i][1])]
    match = sum(M[i][0] in ref[i]["fps"] for i in live)
    res = {"fault": fid, "base": v, "live_items": len(live_all), "items_killed_by_memory": [i for i in live_all if i not in M], "clean_fingerprints_equal_to_record": match, "items_changed_function_ran": len(fn), "items_changed_line_ran_clean": len(ln)}
    # watch only functions that exist in both versions and hold a changed line of either side
    NEAR = {}
    for f, s in ch.items():
        a, b = py_functions(pk(v) / f), py_functions(P / "sites" / fid / f); real = {x[0] for l in s["added"] if (x := innermost(a, l))} | {x[0] for l in s["removed"] if (x := innermost(b, l))}
        real = {n for n in real if n in {x[0] for x in a} and n in {x[0] for x in b}}
        for sd, t in (("clean", a), ("null", a), ("fault", b)): NEAR[sd, f] = sorted(x[2] for x in t if x[0] in real)
    if len(ln) and fid != "12742": fn = ln      # where no changed line ran, both versions are the same code
    if fn:
        (P / f"runs/{fid}_items.json").write_text(json.dumps(fn)); D = {}
        for side, site, key, near in (("clean", pk(v), "added", "new"), ("null", nullsite(v), "added", "new"), ("fault", P / "sites" / fid, "removed", "old")):
            lj = f"runs/{fid}_{side}_lines.json"; (P / lj).write_text(json.dumps({f: {"lines": sorted(s[key]), "near": sorted(set(s[key]) | set(NEAR[side, f])), "watch": NEAR[side, f]} for f, s in ch.items()}))
            def go(k, n=2):
                cmd = [str(P / "v" / v / "bin/python"), "trig5.py", "--site", str(site), "--items", f"runs/{fid}_items.json", "--lines", lj, "--out", f"runs/{fid}_t{side}_{k}.json", "--part", f"{k}/2", "--hook-c3sx", str(int(fid == "12742"))]
                if (P / f"runs/{fid}_t{side}_{k}.json").exists() and "--resume" in sys.argv: return
                for _ in range(8):
                    r = subprocess.run(cmd, cwd=P, env=env(site), capture_output=True, text=True)
                    if r.returncode == 0: break
                print(fid, side, r.returncode, r.stdout[-300:].strip(), r.stderr[-300:].strip(), flush=True); assert r.returncode == 0
            with ThreadPoolExecutor(2) as ex: list(ex.map(go, range(2)))
            D[side] = {}
            for k in range(2): D[side].update(json.load(open(P / f"runs/{fid}_t{side}_{k}.json"))["items"])
        both = [i for i in fn if all(i in D[s] for s in D)]; res['items_not_traced_memory'] = [i for i in fn if i not in both]; fn = both
        cmp = lambda s, key: [i for i in fn if D["clean"][i][key] != D[s][i][key]]
        res.update(calls=sum(D["clean"][i]["n"] for i in fn), null_calls_differ=len(cmp("null", "calls")), null_output_differs=len(cmp("null", "final")), items_changed_line_ran_faulty=sum(bool(D["fault"][i]["lines"]) for i in fn),
                   items_function_differs=len(cmp("fault", "calls")), items_output_differs=len(cmp("fault", "final")), example_items=cmp("fault", "calls")[:5], lines_clean=sorted({l for i in fn for l in D["clean"][i]["lines"]}), lines_faulty=sorted({l for i in fn for l in D["fault"][i]["lines"]}))
        res["trigger_items_beyond_null"] = len(set(cmp("fault", "calls")) - set(cmp("null", "calls")))
    (P / f"runs/{fid}_trigger.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res), flush=True)
