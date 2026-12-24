#!/usr/bin/env python3
"""Build the prompts of the two arms and the session order.

    build_prompts.py --study <repository>/study --out <folder>

Arm source gets the file text before the fix. Arm name gets, for the same files, the path and the public names only.
Python public names: module level classes and functions without a leading underscore, and such methods of those classes.
Rust public names: items declared `pub` (fn, struct, enum, trait) and functions exported with #[pyfunction], outside test modules.
"""
import argparse, ast, hashlib, json, random, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--study", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
T = {k: (HERE / f"PROMPT_{k.upper()}.md").read_text(encoding="utf-8") for k in ("source", "name")}
F = (ast.FunctionDef, ast.AsyncFunctionDef)


def py_names(text):
    out = []
    for n in ast.parse(text).body:
        if isinstance(n, F) and not n.name.startswith("_"):
            out.append(n.name)
        elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
            out.append(n.name)
            out += [f"{n.name}.{m.name}" for m in n.body if isinstance(m, F) and not m.name.startswith("_")]
    return list(dict.fromkeys(out))


def rust_names(text):
    text = re.split(r"#\[cfg\(test\)\]\s*(?:pub\s+)?mod\s", text)[0]
    pub = [(m.start(), m[1]) for m in re.finditer(r"^\s*pub(?:\([^)]*\))?\s+(?:const\s+|unsafe\s+|async\s+)*(?:fn|struct|enum|trait)\s+(\w+)", text, re.M)]
    exp = [(m.start(), m[1]) for m in re.finditer(r"#\[pyfunction\][^{;]*?\bfn\s+(\w+)", text, re.S)]
    return list(dict.fromkeys(n for _, n in sorted(pub + exp)))


order, sums = [], []
for d in sorted(p for p in (a.study / "inputs").iterdir() if p.is_dir()):
    man = json.loads((d / "MANIFEST.json").read_text(encoding="utf-8"))
    src, nam = [], []
    for f in man["files"]:
        t, rs = (d / f).read_text(encoding="utf-8"), f.endswith(".rs")
        src.append(f"### {f}\n\n```{'rust' if rs else 'python'}\n{t}\n```")
        names = rust_names(t) if rs else py_names(t)
        nam.append(f"### {f}\n\n" + ("\n".join(f"- `{x}`" for x in names) or "(no public names)"))
    for arm, blocks in (("source", src), ("name", nam)):
        b = T[arm].replace("{FILES}", "\n\n".join(blocks)).encode("utf-8")
        p = a.out / arm / f"{man['fault']}.md"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        order += [f"{arm}/{man['fault']}/{r}" for r in (1, 2, 3)]
        sums.append(f"{hashlib.sha256(b).hexdigest()}  {arm}/{man['fault']}.md")
random.Random(20261228).shuffle(order)
(a.out / "SESSION_ORDER.json").write_text(json.dumps(order, indent=0))
(a.out / "PROMPTS.sha256").write_text("\n".join(sums) + "\n")
print(len(order), "sessions", len(sums), "prompts")
