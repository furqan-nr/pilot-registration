import json, os
from pathlib import Path
P = Path("/work/suite"); R = Path("/work/repos/r4"); C = Path("/work/repos/cart1")
BASES = {"1.2.4": ["11940", "12637", "12742"], "2.0.3": ["14304"], "2.1.2": ["14186", "14330"], "2.2.3": ["14716", "14728", "14938"]}
def pk(v): return next((P / "v" / v / "lib").glob("python3*")) / "site-packages"
def env(site): return dict(os.environ, PYTHONPATH=f"{site}:{R}:{C}/cart/src:{C}/obsaware/src", PYTHONHASHSEED="0", RAYON_NUM_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", QISKIT_IN_PARALLEL="TRUE", QISKIT_NUM_PROCS="2")   # Sabre trials follow this number, 2 reproduces the registered sessions
def items(v):
    d = next((P / "sess").glob(f"*{v}/**/clean.json")); ref = json.loads(d.read_text()); s = json.loads((d.parent / "items.json").read_text())["S5"]
    return [i for i in s if not ref[i]["fail"]], ref
