#!/usr/bin/env python3
"""Draw the 40 programs of the source arm for triage, as fixed in PROTOCOL.md section 4.

    draw_triage.py --arm <out/source of run_arm.sh> --out <triage folder>

A program fails on clean Qiskit if it does not run to its end, or if at least one of its checks is not passed there.
The draw is random.Random(20261228).sample on the sorted names. Prints counts only.
"""
import argparse, csv, json, random
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--arm", type=Path, required=True); ap.add_argument("--out", type=Path, required=True); ap.add_argument("-n", type=int, default=40)
a = ap.parse_args()
rows = lambda p: [json.loads(x) for x in p.read_text().splitlines() if x]
cand = {p["name"]: p["code"] for p in rows(a.arm / "candidates.jsonl")}; clean = {r["name"]: r for r in rows(a.arm / "clean.jsonl")}
stops = sorted(set(cand) - set(clean)); checks = sorted(n for n, r in clean.items() if any(x[1] != "pass" for x in (r.get("asserts") or [])))
fail = sorted(set(stops) | set(checks))
print(f"{len(cand)} programs, {len(stops)} do not run to their end, {len(checks)} fail a check, {len(fail)} in all ({100 * len(fail) / len(cand):.0f}%)")
pick = random.Random(20261228).sample(fail, min(a.n, len(fail))); (a.out / "programs").mkdir(parents=True, exist_ok=True)
with (a.out / "triage.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["no", "program", "how_it_fails", "failing_checks", "minutes", "label", "reason", "coder"])
    for i, n in enumerate(pick, 1):
        (a.out / "programs" / f"{i:02d}.py").write_text(cand[n], encoding="utf-8")
        bad = [k for k, x in enumerate(clean[n].get("asserts") or []) if x[1] != "pass"] if n in clean else []
        w.writerow([i, n, "stops" if n in stops else "check", " ".join(map(str, bad)), "", "", "", ""])
print(len(pick), "drawn. Labels: new defect, known defect, wrong test, unresolved")
