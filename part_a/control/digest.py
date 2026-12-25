"""Turns the stored runs of one fault into plain JSON. Runs in the clean installation, because the runs hold circuits.   digest.py RUNDIR"""
import json, pathlib, pickle, sys
d = pathlib.Path(sys.argv[1])
for p in d.glob("*.pkl"):
    x = pickle.load(open(p, "rb"))
    x["rows"] = [{k: r.get(k) for k in ("key", "unit", "test", "label", "exc", "frame", "compile", "may_raise", "plain", "convert_error", "bind_error")} for r in x["rows"]]
    x["site"] = str(x["site"]); p.with_suffix(".json").write_text(json.dumps(x, default=str))
