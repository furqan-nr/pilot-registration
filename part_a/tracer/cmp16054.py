"""16054: compare the result of the pass, circuit and global phase, between two installations."""
import json, math
def load(t):
    d = {}
    for k in (0, 1):
        for l in open(f"runs/res2_{t}.{k}.jsonl"): i, r, e = json.loads(l); d[i] = (r, e)
    return d
D = {t: load(t) for t in ("wheel", "clean", "fault")}; out = {}
for a, b in (("wheel", "clean"), ("clean", "fault")):
    n = dict(items=0, calls=0, crash_differs=0, circuit=0, phase_any=0, phase_round10=0, phase_mod_2pi=0); ex = []
    for i in D[a]:
        if i not in D[b]: continue
        x, y = D[a][i], D[b][i]; n["items"] += 1; n["calls"] += len(x[0]); n["crash_differs"] += x[1] != y[1]; f = [0] * 4
        for u, v in zip(x[0], y[0]):
            f[0] |= u[0] != v[0]
            if u[1] != v[1]:
                f[1] = 1
                if isinstance(u[1], float) and isinstance(v[1], float):
                    d = abs(u[1] - v[1]); f[2] |= round(u[1], 10) != round(v[1], 10); f[3] |= min(d % (2 * math.pi), 2 * math.pi - d % (2 * math.pi)) > 1e-9
                    if d > 1e-9: ex.append([i, u[1], v[1]])
                else: f[2] = f[3] = 1
        for k, z in zip(("circuit", "phase_any", "phase_round10", "phase_mod_2pi"), f): n[k] += z
    out[f"{a} vs {b}"] = dict(n, large=ex); print(a, b, n, ex)
json.dump(out, open("runs/16054_pass_result.json", "w"), indent=1)
