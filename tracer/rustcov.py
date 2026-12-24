"""Line reach for Rust fixes, both sides, exact counts: runs during compilation minus runs during construction of the input alone.
Usage: rustcov.py IDS...   needs runs/{build,comp,gbuild,gcomp}.profdata (clean build and group build)."""
import difflib, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from faultinfo import changed_in_tree
W = Path(os.environ["LOSS_ROOT"]); C = Path(os.environ["CART_ROOT"])
T = Path.home() / ".rustup/toolchains/1.89-x86_64-unknown-linux-gnu/lib/rustlib/x86_64-unknown-linux-gnu/bin/llvm-cov"
ids = sys.argv[1:]
ch = {i: {f: s for f, s in changed_in_tree(C / f"r3/patches/{i}.diff", W / "src_cov", W / "tmp" / i).items() if f.endswith(".rs") and "/tests/" not in f} for i in ids}
files = sorted({f for c in ch.values() for f in c})
def counts(prof, site, src):
    out = subprocess.run([T, "export", "-format=lcov", str(W / site / "qiskit/_accelerate.abi3.so"), f"-instr-profile={W}/runs/{prof}.profdata",
                          *[str(W / src / f) for f in files]], capture_output=True, text=True, check=True).stdout
    res, cur = {}, None
    for l in out.splitlines():
        if l.startswith("SF:"): cur = res.setdefault(str(Path(l[3:]).relative_to(W / src)), {})
        elif l.startswith("DA:"):
            n, c = l[3:].split(",")[:2]; cur[int(n)] = int(c)
    return res
nb, nc = counts("build", "site_cov", "src_cov"), counts("comp", "site_cov", "src_cov")
ob, oc = counts("gbuild", "site_gcov", "src_gcov"), counts("gcomp", "site_gcov", "src_gcov")
def side(b, c, f, lines):
    ex = sorted(l for l in lines if l in c.get(f, {}))
    return len(ex), {l: c[f][l] - b.get(f, {}).get(l, 0) for l in ex if c[f][l] > b.get(f, {}).get(l, 0)}
def to_group(i, f, lines):
    """Line numbers of one reverted file in the tree where all ten fixes are reverted together."""
    a = (W / "tmp" / i / "a" / f).read_text().splitlines(); g = (W / "src_gcov" / f).read_text().splitlines()
    m = {x + k + 1: y + k + 1 for x, y, n in difflib.SequenceMatcher(None, a, g, autojunk=False).get_matching_blocks() for k in range(n)}
    miss = [l for l in lines if l not in m]; assert not miss, (i, f, miss)
    return {m[l] for l in lines}
res = {}
for i in ids:
    r = {}
    for f, s in ch[i].items():
        ea, ra = side(nb, nc, f, s["added"]); er, rr = side(ob, oc, f, to_group(i, f, s["removed"]))
        r[f] = {"added": len(s["added"]), "added_executable": ea, "added_ran": ra, "removed": len(s["removed"]), "removed_executable": er, "removed_ran": rr}
    res[i] = {"reach_line": any(v["added_ran"] or v["removed_ran"] for v in r.values()), "files": r}
    print(i, "REACH" if res[i]["reach_line"] else "not reached", {f.split("/")[-1]: f"fixed {len(v['added_ran'])}/{v['added_executable']} faulty {len(v['removed_ran'])}/{v['removed_executable']}" for f, v in r.items()})
(W / "runs/rust_reach.json").write_text(json.dumps(res, indent=1))
