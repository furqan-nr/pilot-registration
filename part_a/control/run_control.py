#!/usr/bin/env python3
"""The control. One command reruns everything:   python3 run_control.py            (all faults whose installation exists)
    python3 run_control.py 11940 12637            some faults
    python3 run_control.py --report               only results.json and the tables, from the stored runs
Stages per fault: with_assertion.py, 1 reference run, 3 clean and 3 faulty runs, determinism lane, side readings S1 and S3. Stored in work/. Finished stages are not repeated.
To rerun from nothing, delete the folder work/."""
import json, os, pickle, subprocess, sys, time
from pathlib import Path
from common import CTRL, FAULTS, python_of, env_of, site_of
SEEDS, LIMIT = ("0", "1", "2", "7", "13"), 600
W = CTRL / "work/runs"

def worker(fid, side, args, hashseed="0", limit=LIMIT):
    extra = [CTRL]; clean_libs = next(iter(sorted((Path(python_of(fid)).parents[1] / "lib").glob("python3*")))) / "site-packages"
    t = time.time()
    try: p = subprocess.run(["nice", "-n", "5", python_of(fid), str(CTRL / "worker.py"), *map(str, args)], cwd=CTRL / "work", env=env_of(fid, side, extra + [clean_libs], hashseed=hashseed),
                            capture_output=True, text=True, timeout=limit)
    except subprocess.TimeoutExpired: return dict(status="hang", s=round(time.time() - t))
    return dict(status="ok" if p.returncode == 0 else "died", code=p.returncode, err=p.stderr[-1500:] if p.returncode else "", s=round(time.time() - t))

def stage(fid, name, fn):
    d = W / fid; d.mkdir(parents=True, exist_ok=True); s = d / "status.json"; st = json.loads(s.read_text()) if s.exists() else {}
    if name in st and st[name]["status"] == "ok": return st[name]
    r = fn(); st = json.loads(s.read_text()) if s.exists() else {}; st[name] = r; s.write_text(json.dumps(st, indent=1))
    print(time.strftime("%H:%M:%S"), fid, name, r["status"], r.get("s"), r.get("err", "")[-300:], flush=True); return r

def run(fid):
    d = W / fid; ref = d / "ref.pkl"; big = 3600 if fid == "14304" else LIMIT       # 14304: a pass over the units takes 40 CPU seconds, a judged run needs several passes
    stage(fid, "ref", lambda: worker(fid, "clean", ["judge", fid, ref], limit=big))
    for i in range(3):
        for side in ("clean", "faulty"): stage(fid, f"{side}{i}", lambda: worker(fid, side, ["judge", fid, d / f"{side}{i}.pkl", ref], limit=big))
    for i in range(3):
        for side in ("clean", "faulty"):
            if (d / f"{side}{i}.pkl").exists(): stage(fid, f"s1_{side}{i}", lambda: worker(fid, "clean", ["s1", fid, d / f"s1_{side}{i}.json", d / f"{side}{i}.pkl", ref], limit=big))
    n = 3 if pickle_cpu(fid) > 10 else 10
    for i in range(3):
        for side in ("clean", "faulty"):
            for h in SEEDS: stage(fid, f"det_{side}{i}_{h}", lambda: worker(fid, side, ["det", fid, d / f"det_{side}{i}_{h}.json", n], hashseed=h, limit=big))

def pickle_cpu(fid):
    p = CTRL / f"work/runs/{fid}/cpu.json"
    if not p.exists():
        r = subprocess.run([python_of(fid), "-c", "import pickle,sys,json; print(json.dumps(pickle.load(open(sys.argv[1],'rb'))['cpu']))", str(W / fid / "ref.pkl")], env=env_of(fid, "clean", [CTRL]), capture_output=True, text=True)
        p.write_text(r.stdout)
    return json.loads(p.read_text())

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--report" not in sys.argv:
        (CTRL / "work").mkdir(exist_ok=True)
        for f in a or sorted(FAULTS, key=lambda f: (FAULTS[f]["rust"], f == "14304", f)):
            if not site_of(f, "faulty") or not site_of(f, "clean"): print(f, "no installation yet"); continue
            subprocess.run([sys.executable, str(CTRL / "with_assertion.py"), f], cwd=CTRL)
            run(f)
            subprocess.run([sys.executable, str(CTRL / "earlier_method.py"), f], cwd=CTRL)
        if not a or "14304" in a: subprocess.run([sys.executable, str(CTRL / "order_14304.py")], cwd=CTRL)
    subprocess.run([sys.executable, str(CTRL / "report.py")], cwd=CTRL); subprocess.run([sys.executable, str(CTRL / "write_md.py")], cwd=CTRL)
