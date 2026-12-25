#!/usr/bin/env python3
"""Step 1 of the control: the triggering tests of each fix, unchanged, on clean and faulty, three times each.
Same procedure as r4/tools/analysis/validate_fix_tests.py: test tree of the base, test files of the fix on top.
First the whole test files once, as in that script (not for the two faults in SLOW), and then only the triggering tests, three times.

    "-p unittest.mock" only loads that module of the standard library. test_preset_passmanagers.py uses it without importing it.
    python3 with_assertion.py [fault ...]        writes work/with/<fault>.json"""
import collections, json, os, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
from common import CTRL, QK, FAULTS, site_of, python_of, env_of, triggers

def parse(xml):
    res = {}
    if not Path(xml).exists(): return res
    for tc in ET.parse(xml).getroot().iter("testcase"):
        bad = [c for c in tc if c.tag in ("failure", "error")]
        r = "skip" if any(c.tag == "skipped" for c in tc) else ("fail" if bad else "pass")
        res[f"{tc.get('classname')}::{tc.get('name')}"] = [r, (bad[0].get("message") or "")[:300] if bad else "",
                                                           (bad[0].text or "").strip().splitlines()[-1][:200] if bad and bad[0].text else ""]
    return res

def run(fid, side, troot, args, tag):
    with tempfile.TemporaryDirectory(dir=CTRL / "work") as t:
        x = f"{t}/r.xml"
        try:
            p = subprocess.run(["nice", "-n", "5", python_of(fid), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "unittest.mock", f"--junitxml={x}", *args], cwd=troot,
                               env=env_of(fid, side, [str(troot), str(CTRL / "extra")], {"RUST_BACKTRACE": "0"}), capture_output=True, text=True, timeout=1800)
        except subprocess.TimeoutExpired: return {"_error": "timeout"}
        r = parse(x)
        return r or {"_error": (p.stdout + p.stderr)[-800:]}

SLOW = {"14728", "14304"}      # only the triggering tests are run, three times. RULES.md section 8 asks for no more

def main():
    (CTRL / "work/with").mkdir(parents=True, exist_ok=True)
    for fid in (sys.argv[1:] or FAULTS):
        f = FAULTS[fid]; out = CTRL / f"work/with/{fid}.json"
        if out.exists() or not site_of(fid, "faulty"): continue
        git = lambda *a: subprocess.run(["git", "-C", str(QK), *a], capture_output=True, check=True).stdout
        with tempfile.TemporaryDirectory(dir=CTRL / "work") as t:
            troot = Path(t)
            subprocess.run(["tar", "x", "-C", t], input=git("archive", f["base"], "test"), check=True)
            files = [x for x in git("show", "--name-only", "--format=", f["commit"], "--", "test/").decode().split() if x.endswith(".py")]
            for x in files:
                (troot / x).parent.mkdir(parents=True, exist_ok=True); (troot / x).write_bytes(git("show", f"{f['commit']}:{x}"))
            trig = triggers(fid)
            tf = sorted({t_.split("::")[0].rsplit(".", 1)[0].replace(".", "/") + ".py" for t_ in trig})
            ids = [t_.split("::")[0].rsplit(".", 1)[0].replace(".", "/") + ".py::" + t_.split("::")[0].rsplit(".", 1)[1] + "::" + t_.split("::")[1] for t_ in trig]
            rec = {"fault": fid, "base": f["base"], "commit": f["commit"], "fix_test_files": files, "triggers": trig, "whole_files": {}, "only_triggers": {}}
            for side in ("clean", "faulty"):
                w = run(fid, side, troot, tf, "w") if fid not in SLOW else {"_error": "not run, the whole files take more than 15 minutes"}
                rec["whole_files"][side] = {"counts": dict(collections.Counter(v[0] for v in w.values() if isinstance(v, list))), "error": w.get("_error"),
                                            "triggers": {k: w.get(k) for k in trig}}
                rec["only_triggers"][side] = [{k: r.get(k) for k in trig} if "_error" not in r else r for r in (run(fid, side, troot, ids, i) for i in range(3))]
            ok = lambda s, k, v: all((r.get(k) or ["?"])[0] == v for r in rec["only_triggers"][s])
            rec["confirmed_alone"] = [k for k in trig if ok("clean", k, "pass") and ok("faulty", k, "fail")]
            W = rec["whole_files"]
            rec["confirmed_whole_file_once"] = [k for k in trig if (W["clean"]["triggers"][k] or ["?"])[0] == "pass" and (W["faulty"]["triggers"][k] or ["?"])[0] == "fail"]
            out.write_text(json.dumps(rec, indent=1))
            print(fid, "triggers", len(trig), "alone x3", len(rec["confirmed_alone"]), "whole file", len(rec["confirmed_whole_file_once"]),
                  W["clean"]["counts"], W["faulty"]["counts"], W["clean"]["error"] or "", flush=True)

if __name__ == "__main__": main()
