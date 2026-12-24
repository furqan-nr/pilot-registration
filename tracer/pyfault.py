"""Trace one Python-only fault: build its site, choose changed functions, run clean and faulty, compare."""
import json, os, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from faultinfo import changed_in_tree, innermost, py_functions
W = Path(os.environ["LOSS_ROOT"]); C = Path(os.environ["CART_ROOT"])      # working folder, and the released selection package
fid, clean = sys.argv[1], W / "site_pypi"
patch = C / f"r3/patches/{fid}.diff"
site = W / "sites" / fid
shutil.rmtree(site, ignore_errors=True)
site.mkdir(parents=True)
subprocess.run(["cp", "-rs", str(clean / "qiskit"), str(site / "qiskit")], check=True)
for d in clean.glob("qiskit-*.dist-info"):          # entry points: without them no transpiler plugin is found
    os.symlink(d, site / d.name)
ch = {f: s for f, s in changed_in_tree(patch, clean, W / "tmp" / fid).items() if f.startswith("qiskit/") and f.endswith(".py")}
for f in ch:
    t = site / f; t.unlink(); shutil.copy(clean / f, t)
subprocess.run(["git", "apply", "-R", "--include=qiskit/*", str(patch)], cwd=site, check=True)
for f in ch:
    assert (site / f).read_bytes() != (clean / f).read_bytes()
watch, info = [], {}
for f, s in ch.items():
    new, old = py_functions(clean / f), py_functions(site / f)
    names = {x[0] for l in s["new"] if (x := innermost(new, l))} | {x[0] for l in s["old"] if (x := innermost(old, l))}
    both = {x[0] for x in new} & {x[0] for x in old}
    mod = f[:-3].replace("/", ".").removesuffix(".__init__")
    watch += [f"{mod}:{n}" for n in sorted(names & both) if "<locals>" not in n]
    info[f] = {"changed_functions": sorted(names), "only_one_version": sorted(names - both)}
env = lambda s: dict(os.environ, PYTHONPATH=f"{s}:{C}/cart/src:{C}/obsaware/src", PYTHONHASHSEED="0", RAYON_NUM_THREADS="1",
                     OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", QISKIT_IN_PARALLEL="TRUE")
run = lambda s, o: subprocess.run([str(W / "run/bin/python"), str(Path(__file__).parent / "record.py"), "--site", str(s), "--out", str(o), "--watch", *watch,
                                   "--cover", *ch], env=env(s), check=True, capture_output=True, text=True).stdout.strip()
a, b = W / f"runs/{fid}_clean.json", W / f"runs/{fid}_fault.json"
print("reused" if a.exists() else run(clean, a), "|", run(site, b))
x, y = json.loads(a.read_text()), json.loads(b.read_text())
out = {"fault": fid, "watched": watch, "files": info}
reach_new = {f: sorted(set(x["lines"][f]) & s["added"]) for f, s in ch.items()}
reach_old = {f: sorted(set(y["lines"][f]) & s["removed"]) for f, s in ch.items()}
out["changed_lines_run_fixed"], out["changed_lines_run_faulty"] = reach_new, reach_old
out["reach_line"] = any(reach_new.values()) or any(reach_old.values())
out["functions_run"] = sorted({c[0] for u in x["units"].values() for c in u["calls"]})
out["calls"] = sum(len(u["calls"]) for u in x["units"].values())
def cmp_calls(p, q):
    """A trigger is a call with the same input digest and a different result, or a different call sequence."""
    return sum(i != j for i, j in zip(p, q)) + abs(len(p) - len(q))
out["units_function_differs"] = sum(cmp_calls(x["units"][u]["calls"], y["units"][u]["calls"]) > 0 for u in x["units"])
out["units_pass_differs"] = sum(x["units"][u]["passes"] != y["units"][u]["passes"] for u in x["units"])
out["units_output_differs"] = sum(x["units"][u]["final"] != y["units"][u]["final"] for u in x["units"])
n_crash = lambda d: sum(u["final"].startswith("crash") for u in d["units"].values())
out["units_crash_clean"], out["units_crash_faulty"] = n_crash(x), n_crash(y)
(W / f"runs/{fid}_result.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
