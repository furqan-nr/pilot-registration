#!/usr/bin/env python3
"""Decision of Part B, as fixed in PROTOCOL.md section 4.

    decide.py --source <out/source of run_arm.sh> --name <out/name of run_arm.sh> --out <file.json>

A fault counts for an arm if a program that was written for this fault, in at least one of its three sessions, is validated.
"""
import argparse, json
from pathlib import Path

EXISTING = {"16834", "17318", "17359"}      # faults found by the best existing suite, known before this pilot
ap = argparse.ArgumentParser()
ap.add_argument("--source", type=Path, required=True); ap.add_argument("--name", type=Path); ap.add_argument("--out", type=Path)
a = ap.parse_args()


def load(d):
    s = json.loads((d / "corpus_summary.json").read_text()); own, rounds, dropped = {}, {"1": set(), "2": set(), "3": set()}, []
    ids = sorted(p.stem for p in (d / "faults").glob("*.json") if "." not in p.stem and p.stem != "null")
    assert len(ids) == 44, f"{len(ids)} fault results, expected 44"
    for f in ids:
        r = json.loads((d / "faults" / f"{f}.json").read_text()); assert not r.get("error"), (f, r.get("error"))
        c = json.loads((d / "faults" / f"{f}.confirmed.json").read_text()); rerun = {n for v in c["signatures"].values() for n in v}
        lost = {n for n in r["alarms"] if n.split(":")[1] == f} - rerun
        if lost: dropped.append([f, len(lost)])
        vp = d / "faults" / f"{f}.validated.json"
        ok = [n for n, v in json.loads(vp.read_text())["programs"].items() if v["validated"] and n.split(":")[1] == f] if vp.exists() else []
        if ok:
            own[f] = len(ok)
            for n in ok: rounds.setdefault(n.split(":")[2][1:2], set()).add(f)
    return own, {k: sorted(v) for k, v in rounds.items() if v}, dict(candidates=s["candidates"], run_on_clean=s["valid"], own_alarms_not_confirmed_again=dropped,
                                             null_alarms=json.loads((d / "faults" / "null.json").read_text())["alarming_programs"], results=len(ids))


src, sr, si = load(a.source); S = set(src)
lead = len(S - EXISTING) - len(EXISTING - S)
if lead < 4: dec = "STOP Part B and publish the loss map alone"
elif len(S) >= 10 and lead >= 6: dec = "GO"
else: dec = "CONTINUE ONLY IF at least 60 fresh active faults are likely"
res = {"source": {"found": len(S), "of": si["results"], "faults": sorted(S), "by_session_round": sr, **si}, "existing_tests": sorted(EXISTING),
       "only_source": sorted(S - EXISTING), "only_existing": sorted(EXISTING - S), "net_lead": lead, "decision": dec}
if a.name:
    nam, nr, ni = load(a.name); N = set(nam)
    res["name"] = {"found": len(N), "of": ni["results"], "faults": sorted(N), "by_session_round": nr, **ni}
    res["only_source_against_name"], res["only_name"] = sorted(S - N), sorted(N - S)
    res["wording"] = "the claim speaks of the component's location" if len(N) >= len(S) - 2 else "the claim may speak of the component's source code"
txt = json.dumps(res, indent=1); print(txt)
if a.out: a.out.write_text(txt + "\n")
