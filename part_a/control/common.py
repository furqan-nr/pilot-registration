"""Paths, faults and environment shared by the control scripts."""
import json, os
from pathlib import Path
CTRL = Path(__file__).resolve().parent
S5 = CTRL.parent
EXT = Path("/work/repos")
QK, R4, FMO, CART, QD = EXT / "qk", EXT / "r4", EXT / "o_Fault-matched-Oracles", EXT / "cart1", EXT / "o_qiskit-change-targeted-testing/qdiscover"
_B = {"1.2.4": ["11940", "12637", "12742"], "1.4.6": ["12752", "13634"], "2.0.3": ["14304"], "2.1.2": ["14186", "14330", "14363", "14765"],
      "2.2.3": ["14716", "14728", "14938"], "2.4.2": ["16054"], "2.5.2": ["16362"]}
RUST = {"13634", "14363", "14765", "16054", "16362"}
def _commit(base, fid):
    x = json.loads((R4 / f"builds/r5_inputs/faults_{base}.json").read_text()); x = x["faults"] if isinstance(x, dict) else x
    return next(y["commit"] for y in x if y["id"] == fid)
FAULTS = {f: {"base": b, "commit": _commit(b, f), "rust": f in RUST} for b, fs in _B.items() for f in fs}
def triggers(fid):
    d = json.loads((R4 / "results/r5/posthoc/fix_test_validation.json").read_text())
    return next(r["triggering"] for r in d if r["fault"] == fid and r["base"] == FAULTS[fid]["base"])
def python_of(fid): return str(S5 / "v" / FAULTS[fid]["base"] / "bin/python")
def site_of(fid, side):
    """Folder that holds qiskit, or None when it does not exist yet."""
    b, rust = FAULTS[fid]["base"], FAULTS[fid]["rust"]
    if rust:
        n = f"site_{b}_clean" if side == "clean" else f"site_{b}_{fid}"
        p = S5 / "b" / n; return p if (p / "qiskit/_accelerate.abi3.so").exists() else None
    if side == "clean": return next((S5 / "v" / b / "lib").glob("python3*")) / "site-packages"
    return S5 / "sites" / fid
def env_of(fid, side, extra=(), more=None, hashseed="0"):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "QISKIT"))}
    e.update(PYTHONPATH=":".join([str(site_of(fid, side)), *map(str, extra)]), PYTHONHASHSEED=hashseed, RAYON_NUM_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
             MKL_NUM_THREADS="1", QISKIT_IN_PARALLEL="TRUE", LLVM_PROFILE_FILE="/dev/null", PYTHONDONTWRITEBYTECODE="1")
    e.update(more or {}); return e
