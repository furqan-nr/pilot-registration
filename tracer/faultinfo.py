"""Changed lines and changed functions of a fix, on the fixed side (new) and the faulty side (old)."""
import ast
import re
from pathlib import Path


def changed(patch_text):
    """{file: {"new", "old", "added", "removed"}}. `added` (fixed side) and `removed` (faulty side) are the changed
    lines themselves and decide Reach. `new` and `old` also hold the neighbouring line and only locate the function."""
    out, cur, new, old = {}, None, 0, 0
    for line in patch_text.splitlines():
        if line.startswith("+++ b/"):
            cur = out.setdefault(line[6:], {"new": set(), "old": set(), "added": set(), "removed": set()})
        elif line.startswith("--- "):
            cur = None if line.startswith("--- /dev/null") else cur
        elif line.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line)
            old, new = int(m[1]), int(m[2])
        elif cur is None:
            continue
        elif line.startswith("+"):
            cur["added"].add(new); cur["new"].add(new); cur["old"].add(old); new += 1
        elif line.startswith("-"):
            cur["removed"].add(old); cur["old"].add(old); cur["new"].add(new); old += 1
        elif line.startswith(" "):
            new += 1; old += 1
    return out


def py_functions(path):
    """[(qualified name, first line, last line)] for every function and method in a Python file."""
    out = []

    def walk(node, prefix):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append((prefix + c.name, c.lineno, c.end_lineno)); walk(c, prefix + c.name + ".<locals>.")
            elif isinstance(c, ast.ClassDef):
                walk(c, prefix + c.name + ".")
            else:
                walk(c, prefix)
    walk(ast.parse(Path(path).read_text()), "")
    return out


def innermost(functions, line):
    enc = [f for f in functions if f[1] <= line <= f[2]]
    return max(enc, key=lambda f: f[1]) if enc else None


def changed_in_tree(patch, clean_root, tmp):
    """Same as `changed`, but numbered by the study's own source tree. A patch keeps the line numbers of the commit it came
    from, and those are shifted in another release, so its hunk headers must never be used for Reach."""
    import shutil, subprocess
    files = [f for f in changed(Path(patch).read_text()) if (Path(clean_root) / f).exists()]
    tmp = Path(tmp); shutil.rmtree(tmp, ignore_errors=True)
    for side in ("a", "b"):
        for f in files:
            (tmp / side / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(Path(clean_root) / f, tmp / side / f)
    inc = [f"--include={f}" for f in files]
    subprocess.run(["git", "apply", "-R", *inc, str(Path(patch).resolve())], cwd=tmp / "a", check=True)
    text = ""
    for f in files:
        text += subprocess.run(["diff", "-u", "--label", f"a/{f}", "--label", f"b/{f}", f"a/{f}", f"b/{f}"], cwd=tmp, capture_output=True, text=True).stdout
    out = changed(text)
    for f, s in out.items():                      # self check: the added lines must hold the text the fix added
        src = (tmp / "b" / f).read_text().splitlines(); add = {l[1:] for l in text.splitlines() if l.startswith("+")}
        assert all(src[n - 1] in add for n in s["added"]), (patch, f)
    return out
