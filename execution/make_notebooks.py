#!/usr/bin/env python3
"""Build one Kaggle notebook per arm. Each holds its programs, the hash file and run_arm.sh.

    make_notebooks.py --programs <folder of collect.py> --out <folder>
"""
import argparse, base64, hashlib, io, json, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument("--programs", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
FIND = '''import base64, glob, hashlib, io, os, tarfile, zipfile
BASE = "/kaggle/temp" if os.path.isdir("/kaggle/temp") else "/tmp"
JOB = BASE + "/partb_job"; os.makedirs(JOB, exist_ok=True)
def find():
    for root in ("/kaggle/input", BASE + "/q1_unzipped"):
        hit = glob.glob(root + "/**/wheels/null", recursive=True)
        if hit: return os.path.dirname(os.path.dirname(hit[0]))
PKG = find()
if PKG is None:                       # the dataset still holds the zip file
    for z in glob.glob("/kaggle/input/**/*.zip", recursive=True):
        zipfile.ZipFile(z).extractall(BASE + "/q1_unzipped")
    PKG = find()
assert PKG, "q1-baselines-pkg is not attached. Use Add Input on the right side."
n = len(glob.glob(PKG + "/wheels/*/*.whl")); print("package:", PKG, "| count:", n); assert n == 19, "expected 19 wheels"
missing = [f for f in ("repo/FROZEN.sha256", "programs.jsonl", "rust.tsv", "faults_all.txt", "requirements_clean.txt") if not os.path.exists(PKG + "/" + f)]
assert not missing, missing
print("PACKAGE OK")'''
for arm in ("source", "name"):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:xz") as t:
        for f, d in ((f"programs_{arm}.jsonl", a.programs), ("PROGRAMS.sha256", a.programs), ("run_arm.sh", HERE)):
            i = tarfile.TarInfo(f); raw = (d / f).read_bytes(); i.size, i.mode = len(raw), 0o755; t.addfile(i, io.BytesIO(raw))
    raw = b.getvalue(); h = hashlib.sha256(raw).hexdigest()
    code = f'DATA = "{base64.b85encode(raw).decode()}"\nraw = base64.b85decode(DATA); assert hashlib.sha256(raw).hexdigest() == "{h}"\ntarfile.open(fileobj=io.BytesIO(raw), mode="r:xz").extractall(JOB)\nprint("PROGRAMS OK", sum(1 for _ in open(JOB + "/programs_{arm}.jsonl")))'
    cell = lambda s: {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}
    nb = {"cells": [{"cell_type": "markdown", "metadata": {}, "source": f"# Part B, arm {arm}\n\nSettings: CPU, Internet ON. Input: `q1-baselines-pkg`. Change nothing, run all cells."}, cell(FIND), cell(code),
                    cell(f'!bash {{JOB}}/run_arm.sh {arm} "{{PKG}}"\n!ls -la /kaggle/working/*.tar.gz')],
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    (a.out / f"partb_{arm}.ipynb").write_text(json.dumps(nb), encoding="utf-8"); print(arm, "notebook", len(code) // 1024, "kB")
