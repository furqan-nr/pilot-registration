#!/usr/bin/env python3
"""Applies RULES.md sections 6 and 7 to the stored runs and writes results.json and work/tables.md."""
import json, subprocess
from collections import Counter
from common import CTRL, FAULTS, env_of, python_of, site_of
W = CTRL / "work"; SEEDS = ("0", "1", "2", "7", "13")
SCREEN = ("exact", "structural", "quality", "performance")
MATCHED = ("contract", "contract_v2", "mr1", "global_phase", "probe", "determinism")
J = lambda p: json.loads(p.read_text()) if p.exists() else None

def fault(fid):
    f = FAULTS[fid]; d = W / "runs" / fid; r = {"fault": fid, "base": f["base"], "rust": f["rust"]}
    w = J(W / f"with/{fid}.json")
    if w:
        trig = w["triggers"]; F = w["only_triggers"]["faulty"]
        kinds = Counter((x["_error"] if "_error" in x else ((x[t] or ["?", "", ""])[1].split(":")[0].split("\n")[0] or "?")) for x in F[:1] for t in trig if "_error" in x or (x[t] or ["?"])[0] == "fail")
        r["with_assertion"] = dict(triggers=len(trig), confirmed=len(w["confirmed_alone"]), confirmed_whole_file_once=len(w["confirmed_whole_file_once"]), noticed=bool(w["confirmed_alone"]),
                                   how=dict(kinds), example=next(((x[t] or ["", "", ""])[1][:200] for x in F[:1] for t in trig if "_error" not in x and (x[t] or ["?"])[0] == "fail"), ""), tests=w["confirmed_alone"])
    st = J(d / "status.json") or {}
    need = ["ref"] + [f"{s}{i}" for s in ("clean", "faulty") for i in range(3)]
    if any(n not in st for n in need): r["verdict"], r["why"] = "unknown", "the runs are not finished"; return r
    subprocess.run([python_of(fid), str(CTRL / "digest.py"), str(d)], env=env_of(fid, "clean", [CTRL]), check=True, cwd=W)
    if any(st[n]["status"] != "ok" for n in need if not n.startswith("faulty")): r["verdict"], r["why"] = "unknown", "a clean run did not finish"; return r
    ref, C = J(d / "ref.json"), [J(d / f"clean{i}.json") for i in range(3)]
    T = [J(d / f"faulty{i}.json") if st[f"faulty{i}"]["status"] == "ok" else None for i in range(3)]
    dead = [st[f"faulty{i}"]["status"] for i in range(3) if T[i] is None]
    r["process_deaths"] = dead
    keys = [x["key"] for x in ref["rows"]]
    row = lambda run: {x["key"]: x for x in run["rows"]} if run else {}
    CR, TR = [row(x) for x in C], [row(x) for x in T]
    r["units"] = len({x["unit"] for x in ref["rows"]}); r["calls"] = sum(not x["label"].startswith("see ") for x in ref["rows"])
    r["silent_nondeterminism_of_clean"] = [k for k in keys if any(c.get(k, {}).get("plain") != CR[0].get(k, {}).get("plain") for c in CR)]
    # crash
    crash, partial = [], []
    for k in dict.fromkeys(keys + [k for t in TR for k in t]):
        if k.split(" | ")[1].startswith("see "): continue
        n = sum(bool(t.get(k, {}).get("exc")) for t in TR if t); okc = all(k in c and not c[k]["exc"] for c in CR)
        if k not in keys and k.endswith("(building the input)"): okc = all(k not in c for c in CR)
        if okc and n == 3: crash.append([k, TR[0][k]["exc"][:200], TR[0][k]["frame"]])
        elif okc and n: partial.append(["crash", k])
    ck = {"crash": dict(noticed=bool(crash) or len(dead) == 3, where=crash[:4], calls=len(crash))}
    r["clean_raises_by_design"] = [k for k in keys if ref_exc(ref, k)]
    # checks
    for c in SCREEN + MATCHED + ("S2_structural_always",):
        if c == "determinism": continue
        def g(run, k, c=c):
            if not run: return None
            if c == "performance": return (run["perf"].get(k) or ["na", "not a compilation call"])
            return run["verdicts"].get(k, {}).get(c)
        hit, noisy, sil, na = [], [], 0, Counter()
        for k in keys:
            if k.split(" | ")[1].startswith("see "): continue
            a, b = [g(x, k) for x in C], [g(x, k) for x in T]
            ca, cb = [x[0] if x else "none" for x in a], [x[0] if x else "none" for x in b]
            if ca == ["silent"] * 3 and cb == ["alarm"] * 3: hit.append([k, str(b[0][1])[:250]])
            elif ca == ["silent"] * 3 and "alarm" in cb: noisy.append(k); partial.append([c, k])
            elif "alarm" in ca: noisy.append(k + " (alarm on clean)")
            if ca == ["silent"] * 3 and cb == ["silent"] * 3: sil += 1
            x = a[0] if a[0] and a[0][0] == "na" else b[0]
            if not x: na["no result, the call raised"] += 1
            elif x[0] == "na": na[x[1]] += 1
        na.pop(None, None)
        ck[c] = dict(noticed=bool(hit), calls=len(hit), where=hit[:4], silent_on_both=sil, alarm_on_clean=[x for x in noisy if x.endswith("clean)")], not_repeated=[x for x in noisy if not x.endswith("clean)")], not_applicable=dict(na.most_common(4)))
    # determinism
    D = {s: [[J(d / f"det_{s}{i}_{h}.json") for h in SEEDS] for i in range(3)] for s in ("clean", "faulty")}
    if all(x for s in D.values() for y in s for x in y):
        def distinct(rep, k): return {v for x in rep for v in x["fp"].get(k, [])}
        hit, cl, app, na = [], [], 0, Counter()
        for k in keys:
            if k.split(" | ")[1].startswith("see "): continue
            a, b = [distinct(x, k) for x in D["clean"]], [distinct(x, k) for x in D["faulty"]]
            if not all(a) or any(v.startswith(("unreadable", "raised")) for x in a for v in x): na["no circuit, or the fingerprint cannot be read"] += 1; continue
            app += 1
            if any(len(x) > 1 for x in a): cl.append(k + " (alarm on clean)")
            elif all(len(x) > 1 for x in b): hit.append([k, [len(x) for x in b]])
            elif any(len(x) > 1 for x in b): partial.append(["determinism", k])
        ck["determinism"] = dict(noticed=bool(hit), calls=len(hit), where=hit[:4], silent_on_both=app - len(hit) - len(cl), alarm_on_clean=cl, not_repeated=[], not_applicable=dict(na))
    else: ck["determinism"] = dict(noticed=False, missing=True)
    r["checks"] = ck
    names = [c for c in SCREEN + MATCHED if ck[c]["noticed"]]
    r["noticed_by"] = (["crash"] if ck["crash"]["noticed"] else []) + names
    r["noticed_without_crash"] = bool(names)
    r["partial"] = partial[:10]
    # checks that ran on clean and stopped with an error of their own on faulty. Not an alarm (RULES.md section 4), but listed
    bad = {}
    for c in ("exact", "structural", "quality", "contract", "contract_v2", "mr1", "global_phase", "probe"):
        q = [k for k in keys if all((x["verdicts"].get(k, {}).get(c) or ["?"])[0] == "silent" for x in C) and all(t and str((t["verdicts"].get(k, {}).get(c) or ["", ""])[1]).startswith("check raised") for t in T)]
        if q: bad[c] = [q[0], len(q), str(T[0]["verdicts"][q[0]][c][1])]
    r["check_stopped_with_error_only_on_faulty"] = bad
    r["verdict"] = "yes" if r["noticed_by"] else ("unknown" if partial or ck["determinism"].get("missing") or not r.get("with_assertion", {}).get("noticed") else "no")
    # side readings
    dif = [k for k in keys if CR[0].get(k, {}).get("plain") is not None and all(c.get(k, {}).get("plain") == CR[0][k]["plain"] for c in CR) and all(t.get(k, {}).get("plain") != CR[0][k]["plain"] for t in TR if t)]
    r["S4_differs_from_clean"] = dict(calls=len(dif), of=len(keys), units=len({k.split(" | ")[0] for k in dif}), of_units=r["units"], units_without_difference=sorted({k.split(" | ")[0] for k in keys} - {k.split(" | ")[0] for k in dif})[:6], examples=dif[:6])
    s1 = {s: [J(d / f"s1_{s}{i}.json") for i in range(3)] for s in ("clean", "faulty")}
    if all(x for v in s1.values() for x in v):
        r["S1_noticed_by"] = sorted({c for k in keys for c in ("exact", "structural", "quality", "contract", "contract_v2", "mr1", "global_phase", "probe")
                                     if all((x["verdicts"].get(k, {}).get(c) or ["?"])[0] == "silent" for x in s1["clean"]) and all((x["verdicts"].get(k, {}).get(c) or ["?"])[0] == "alarm" for x in s1["faulty"])})
    r["S2_noticed"] = ck["S2_structural_always"]["noticed"]
    e = J(W / f"earlier/{fid}.json")
    if e: r["S3"] = {k: {x: e[k].get(x) for x in ("extracted", "valid_on_clean", "alarms", "caught", "exposed")} for k in ("as_released", "expanded")}
    return r

def ref_exc(ref, k): return next((x["exc"] for x in ref["rows"] if x["key"] == k), None)

def main():
    R = [fault(f) for f in FAULTS]
    n = len(R); v = Counter(x["verdict"] for x in R)
    counts = dict(faults=n, verdicts=dict(v), noticed_with_crash=sum(x["verdict"] == "yes" for x in R), noticed_without_crash=sum(bool(x.get("noticed_without_crash")) for x in R),
                  noticed_by_screen_without_crash=sum(any(c in SCREEN for c in x.get("noticed_by", [])) for x in R), noticed_by_matched=sum(any(c in MATCHED for c in x.get("noticed_by", [])) for x in R),
                  noticed_by_crash=sum("crash" in x.get("noticed_by", []) for x in R), only_crash=sum(x.get("noticed_by") == ["crash"] for x in R),
                  with_assertion=sum(x.get("with_assertion", {}).get("noticed", False) for x in R),
                  per_check={c: sum(x["checks"][c]["noticed"] for x in R if "checks" in x) for c in ("crash",) + SCREEN + MATCHED},
                  S1=sum(bool(x.get("S1_noticed_by")) for x in R), S2=sum(bool(x.get("S2_noticed")) for x in R), S3_as_released=sum(bool(x.get("S3", {}).get("as_released", {}).get("caught")) for x in R),
                  S3_expanded=sum(bool(x.get("S3", {}).get("expanded", {}).get("caught")) for x in R), S4_input_reaches_the_fault=sum(bool(x.get("S4_differs_from_clean", {}).get("calls")) for x in R))
    (CTRL / "results.json").write_text(json.dumps(dict(rules_sha256=(CTRL / "RULES.sha256").read_text().split()[0], counts=counts, post_hoc_14304_test_order=J(CTRL / "order_14304.json"), faults=R), indent=1))
    def cell(x, c):
        if "checks" not in x: return "?"
        k = x["checks"][c]
        if k["noticed"]: return "**alarm**"
        if c == "crash": return "silent"
        if k.get("missing"): return "?"
        if k.get("not_repeated"): return "unstable"
        if k.get("silent_on_both"): return "silent"
        if k.get("alarm_on_clean"): return "alarm on clean too"
        return "error in check" if c in x["check_stopped_with_error_only_on_faulty"] else "n/a"
    H = ["crash", *SCREEN, *MATCHED]
    t = ["| Fault | Base | With assertion | " + " | ".join(H) + " | Noticed |", "|" + "---|" * (len(H) + 4)]
    for x in R:
        w = x.get("with_assertion", {}); t.append(f"| {x['fault']}{' R' if x['rust'] else ''} | {x['base']} | {w.get('confirmed', '?')} of {w.get('triggers', '?')} fail | " + " | ".join(cell(x, c) for c in H) + f" | {x['verdict']} |")
    (W / "tables.md").write_text("\n".join(t) + "\n"); print("\n".join(t)); print(json.dumps(counts, indent=1))

if __name__ == "__main__": main()
