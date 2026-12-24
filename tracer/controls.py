"""Positive control: the triggers built from the R3 fixes' own tests, run on the clean and the group build. The tracer is only
trusted if it sees a difference where the earlier trigger experiment saw one."""
import json, os, sys, warnings
warnings.filterwarnings("ignore")
import importlib.util
T = os.environ["CART_ROOT"] + "/posthoc/r3_triggers.py"
sp = importlib.util.spec_from_file_location("t", T); t = importlib.util.module_from_spec(sp); sp.loader.exec_module(t)
from obsaware.oracles import fingerprint
out = {}
for f, code in t.SPECS.items():
    if f in ("16963",): continue            # needs several threads and may hang; run apart
    ns = {}; exec(t.PRELUDE + code, ns)
    for uid, qc, fn, basis in ns["UNITS"]:
        try: r = fingerprint(fn(qc))
        except BaseException as e: r = "crash " + type(e).__name__
        out[f"{f}|{uid}"] = r
json.dump(out, open(sys.argv[1], "w")); print(len(out))
