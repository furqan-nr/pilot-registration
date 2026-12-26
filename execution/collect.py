#!/usr/bin/env python3
"""Turn the 264 session answers into one program file per arm and print their hashes. Prints counts only, never a program.

    collect.py --results <folder of run_sessions.py> --order <SESSION_ORDER.json> --out <folder> [--partial]

The parser is the one of the earlier study (study/prompts.py, collect). Rules:
- every planned session must be finished, unless --partial is given (for counting only, no files are written)
- a session that opened anything except its prompt counts as zero programs
- a line that is not valid JSON with a `code` text counts as no program
- only the first five programs of a session are kept, because the prompt asks for exactly five
Program names are gen:<fault>:r<round>.<index>:<name>. The second part names the target fault.
"""
import argparse, collections, hashlib, json, re, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--results", type=Path, required=True); ap.add_argument("--order", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True); ap.add_argument("--partial", action="store_true")
a = ap.parse_args()


def programs(text):
    m = re.search(r"```(?:jsonl|json)?\s*\n(.*?)```", text, re.S)
    body = m.group(1) if m else text
    out, bad = [], 0
    for i, line in enumerate(x for x in body.splitlines() if x.strip()):
        try:
            p = json.loads(line); code = p["code"]
            assert isinstance(code, str) and code.strip()
            out.append((i, re.sub(r"[^a-z0-9_]+", "_", str(p.get("name", i)).lower())[:40], code))
        except Exception:
            bad += 1
    return out, bad


plan = sorted(json.loads(a.order.read_text(encoding="utf-8")))
arms, info, missing = collections.defaultdict(list), collections.defaultdict(collections.Counter), []
for key in plan:
    arm, fault, rnd = key.split("/")
    p = a.results / "responses" / arm / f"r{rnd}" / f"{fault}.json"
    if not p.exists():
        missing.append(key); continue
    rec, c = json.loads(p.read_text(encoding="utf-8")), info[arm]
    assert str(rec["fault"]) == fault and rec["model"] == "claude-opus-5-5", key
    c["sessions"] += 1
    if not rec["audit"]["only_prompt_read"]:
        c["sessions rejected by the audit"] += 1; continue
    c["sessions that read less than the whole prompt"] += rec["audit"]["share_of_prompt_read"] < 1
    got, bad = programs(rec["text"])
    c["lines that are no program"] += bad; c[f"sessions with {len(got)} programs"] += 1; c["programs cut after the fifth"] += max(0, len(got) - 5)
    arms[arm] += [{"name": f"gen:{fault}:r{rnd}.{i}:{n}", "code": code} for i, n, code in got[:5]]
for arm in sorted(info):
    print(arm, "programs", len(arms[arm]), dict(sorted(info[arm].items())))
print("sessions missing:", len(missing), "of", len(plan))
if a.partial:
    print("partial count only, no file written"); sys.exit(0)
if missing:
    sys.exit("Not all sessions are finished. Run run_sessions.py again first.")
a.out.mkdir(parents=True, exist_ok=True); sums = []
for arm in sorted(arms):
    assert len({p["name"] for p in arms[arm]}) == len(arms[arm])
    b = "".join(json.dumps(p) + "\n" for p in arms[arm]).encode("utf-8")
    (a.out / f"programs_{arm}.jsonl").write_bytes(b); sums.append(f"{hashlib.sha256(b).hexdigest()}  programs_{arm}.jsonl")
(a.out / "PROGRAMS.sha256").write_bytes(("\n".join(sums) + "\n").encode()); print("\n".join(sums))
