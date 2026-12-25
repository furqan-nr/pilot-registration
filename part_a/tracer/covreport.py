"""Changed Rust lines that ran for one fault. covreport.py BASE FID SITE-ID (clean or the fault): run count minus construction count."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, "/work/tracer"); from faultinfo import changed_in_tree
P = Path("/work/suite"); T = "/root/.rustup/toolchains/1.89-x86_64-unknown-linux-gnu/lib/rustlib/x86_64-unknown-linux-gnu/bin/llvm-cov"
v, fid, sid = sys.argv[1:4]; src = P / f"b/src_{v}_{sid}"; tree = P / f"b/src_{v}_clean"
ch = {f: s for f, s in changed_in_tree(f"/work/repos/r4/builds/patches/r5/{fid}.diff", tree, P / "tmp" / ("r" + fid)).items() if f.endswith(".rs") and "/tests/" not in f}
def counts(m):
    out = subprocess.run([T, "export", "-format=lcov", str(P / f"b/site_{v}_{sid}/qiskit/_accelerate.abi3.so"), f"-instr-profile={P}/runs/cov_{v}_{sid}_{m}.profdata", *[str(src / f) for f in ch]], capture_output=True, text=True, check=True).stdout
    r, c = {}, None
    for l in out.splitlines():
        if l.startswith("SF:"): c = r.setdefault(str(Path(l[3:]).relative_to(src)), {})
        elif l.startswith("DA:"): a, b = l[3:].split(",")[:2]; c[int(a)] = int(b)
    return r
b, r = counts("build"), counts("run"); key = "added" if sid == "clean" else "removed"; res = {}
for f, s in ch.items():
    txt = (src / f).read_text().splitlines()
    for l in sorted(s[key]):
        if l in r.get(f, {}): res[f"{f}:{l}"] = [r[f][l] - b[f].get(l, 0), b[f].get(l, 0), txt[l - 1].strip()[:80]]
print(fid, sid, "changed lines", {f: len(s[key]) for f, s in ch.items()}, "executable", len(res))
for k, x in res.items(): print("  ", k, "run", x[0], "| while building", x[1], "|", x[2])
json.dump(res, open(P / f"runs/rust_{fid}_{sid}.json", "w"), indent=1)
