#!/usr/bin/env python3
"""List fresh Qiskit fixes for the study. Prints numbers and counts only, never a title, message, diff or test.

    python select_fresh_faults.py --qiskit QISKIT_CLONE --studied studied_faults.csv --until 2027-04-30 --out fresh.csv

A commit is a candidate if it is a first-parent commit on main, adds or changes a release note that has a `fixes`
section, changes Python under qiskit/ or Rust under crates/, and changes a file under test/.
It is fresh if its number is not in the studied list and is above --min-number (a pull request with a lower number
was opened before the model's training cutoff). The issue behind a fix can be older than its pull request, so check
the issue date separately, by script, before the fault is accepted.
"""
import argparse
import collections
import csv
import re
import subprocess


def git(repo, *args, stdin=None):
    r = subprocess.run(["git", "-C", repo, *args], input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"git {args[0]} failed: {r.stderr.strip()[:300]}")
    return r.stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qiskit", required=True)
    ap.add_argument("--studied", required=True)
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--since", default="2026-07-01")
    ap.add_argument("--until", required=True, help="last merge date, included (UTC)")
    ap.add_argument("--min-number", type=int, default=16504)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    with open(a.studied, newline="", encoding="utf-8") as f:
        studied = {r["qiskit_number"] for r in csv.DictReader(f)}

    log = git(a.qiskit, "log", a.ref, "--first-parent", f"--since={a.since}T00:00:00Z", f"--until={a.until}T23:59:59Z",
              "--date=format-local:%Y-%m-%d", "--name-status", "--format=%x01%H%x02%cd%x02%s")
    kept, reasons = [], collections.Counter()
    for block in log.split("\x01")[1:]:
        head, _, body = block.partition("\n")
        commit, date, subject = head.split("\x02", 2)
        files = [(p[0][0], p[-1]) for p in (line.split("\t") for line in body.splitlines()) if len(p) > 1]
        notes = [p for s, p in files if s != "D" and p.startswith("releasenotes/notes/") and p.endswith(".yaml")]
        src = [p for _, p in files if (p.startswith("qiskit/") and p.endswith(".py")) or (p.startswith("crates/") and p.endswith(".rs"))]
        if not notes or not src or not any(p.startswith("test/") for _, p in files):
            continue
        if not any(re.search(r"^fixes:", git(a.qiskit, "show", f"{commit}:{n}"), re.M) for n in notes):
            continue
        m = re.search(r"\(#(\d+)\)\s*$", subject)
        number = m.group(1) if m else ""
        if not number:
            reasons["no number, check by script"] += 1
        elif number in studied:
            reasons["already studied"] += 1
        elif int(number) <= a.min_number:
            reasons["opened before the cutoff"] += 1
        else:
            reasons["fresh"] += 1
            kept.append([number, commit, date, "rust" if any(p.endswith(".rs") for p in src) else "python", len(src)])

    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["qiskit_number", "fix_commit", "merged", "stratum", "source_files"])
        w.writerows(sorted(kept, key=lambda r: int(r[0])))
    print("fixes with tests:", sum(reasons.values()))
    for k, v in reasons.most_common():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
