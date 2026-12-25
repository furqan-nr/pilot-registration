import json, subprocess, sys
sys.path[:0] = ["/work/suite", "/work/tracer"]
from reach_common import *; from faultinfo import *
(P / "pc/items.json").write_text(json.dumps([str(P / "pc/run.py")]))
for v, ids in BASES.items():
    for fid in ids:
        ch = {f: s for f, s in changed_in_tree(R / f"builds/patches/r5/{fid}.diff", pk(v), P / "tmp" / ("pc" + fid)).items() if f.startswith("qiskit/")}; D = {}
        for side, site, key in (("clean", pk(v), "added"), ("null", P / "sites" / f"null_{v}" if (P / "sites" / f"null_{v}").exists() else pk(v), "added"), ("fault", P / "sites" / fid, "removed")):
            L = {}
            for f, s in ch.items():
                a, b = py_functions(pk(v) / f), py_functions(P / "sites" / fid / f); real = {x[0] for l in s["added"] if (x := innermost(a, l))} | {x[0] for l in s["removed"] if (x := innermost(b, l))}
                w = [l for x in (b if side == "fault" else a) if x[0] in real and x[0] in {y[0] for y in a} & {y[0] for y in b} for l in range(x[1], x[2] + 1)]; L[f] = {"lines": sorted(s[key]), "near": sorted(set(s[key]) | set(w)), "watch": w}
            (P / "pc/lines.json").write_text(json.dumps(L)); o = P / f"pc/{fid}_{side}.json"
            for x in (o, Path(str(o) + ".part"), Path(str(o) + ".cur")): x.unlink(missing_ok=True)
            r = subprocess.run([str(P / "v" / v / "bin/python"), "trig5.py", "--site", str(site), "--items", "pc/items.json", "--lines", "pc/lines.json", "--out", str(o), "--part", "0/1", "--scripts", "1", "--hook-c3sx", str(int(fid == "12742"))], cwd=P, env=dict(env(site), PC_FID=fid), capture_output=True, text=True)
            D[side] = list(json.load(open(o))["items"].values())[0] if r.returncode == 0 else r.stderr[-300:]
        if any(isinstance(x, str) for x in D.values()): print(fid, D); continue
        key = lambda d: [c[:3] for c in d["calls"]]
        print(fid, v, "final", D["clean"]["final"][:60], "| lines run clean", len(D["clean"]["lines"]), "faulty", len(D["fault"]["lines"]), "| calls", D["clean"]["n"], D["fault"]["n"], "| null same", key(D["clean"]) == key(D["null"]), "| TRIGGER SEEN", key(D["clean"]) != key(D["fault"]), flush=True)
