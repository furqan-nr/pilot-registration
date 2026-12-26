#!/usr/bin/env python3
"""Continue the generation sessions after a usage limit. Same arguments as generation/run_sessions.py.

    python execution/continue_sessions.py --repo <repo> --out <folder>

The frozen runner is used unchanged on disk, and its hash is checked first. One line behaves differently in memory:
an attempt that the service rejected before the model wrote anything (usage limit, no message of the model in the
record) no longer counts as one of the two allowed attempts. Such attempts stay in sessions.tsv and in transcripts.
A session that stops in the middle still counts as an attempt, as before.
When the limit is reached, this script waits until the reset time named by the service and goes on.
"""
import csv, datetime as dt, hashlib, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = ROOT / "generation" / "run_sessions.py"
OLD = "if len(mine) >= 2:"
NEW = "if len([r for r in mine if r['models'] != '<synthetic>']) >= 2:"


def patched():
    raw = RUNNER.read_bytes().replace(b"\r\n", b"\n")
    want = dict(reversed(x.split("  ")) for x in (ROOT / "SHA256SUMS").read_text().splitlines() if x)["generation/run_sessions.py"]
    if hashlib.sha256(raw).hexdigest() != want:
        sys.exit("generation/run_sessions.py is not the frozen file")
    text = raw.decode("utf-8")
    assert text.count(OLD) == 1
    return text.replace(OLD, NEW)


def rejected(out):
    """Reset time if the last attempt was rejected by a usage limit before the model wrote anything, else None."""
    rows = list(csv.DictReader((out / "sessions.tsv").open(encoding="utf-8"), delimiter="\t"))
    if not rows or rows[-1]["status"] == "finished":
        return None
    r = rows[-1]
    t = out / "transcripts" / r["arm"] / f"{r['fault']}.r{r['round']}.{r['attempt']}.jsonl"
    reset = None
    for line in t.read_text(encoding="utf-8").splitlines():
        try:
            x = json.loads(line)
        except ValueError:
            continue
        if x.get("type") == "rate_limit_event" and x["rate_limit_info"].get("status") == "rejected":
            reset = x["rate_limit_info"].get("resetsAt") or reset
    return reset


if "--child" in sys.argv:
    sys.argv = [str(RUNNER)] + [x for x in sys.argv[1:] if x != "--child"]
    exec(compile(patched(), str(RUNNER), "exec"), {"__name__": "__main__", "__file__": str(RUNNER)})
    sys.exit(0)

patched()
out = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
count = lambda: sum(1 for _ in (out / "sessions.tsv").open(encoding="utf-8")) if (out / "sessions.tsv").exists() else 0
while True:
    before = count()
    code = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child", *sys.argv[1:]]).returncode
    reset = rejected(out)
    if not reset or count() == before:      # finished, another problem, or nothing new was tried
        sys.exit(code)
    wait = max(60, reset + 90 - time.time())
    print(f"Usage limit. Waiting until {dt.datetime.now() + dt.timedelta(seconds=wait):%d %b %H:%M}. Leave this window open, or stop with Ctrl+C and start again later.", flush=True)
    time.sleep(wait)
