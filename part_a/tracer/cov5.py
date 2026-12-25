"""Run the live items of suite S5 (or, with --units r3, the 116 calibration units) on an instrumented build. Nothing else is done with
the results: no fingerprint, no digest, because those call Rust code themselves and would count as reach.
    cov5.py --items ITEMS.json --part K/N --mode build|run"""
import argparse, json, warnings, time
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser(); ap.add_argument("--items"); ap.add_argument("--part", default="0/1"); ap.add_argument("--mode", required=True); ap.add_argument("--units", default="s5")
a = ap.parse_args(); t = time.time(); bad = 0
if a.units == "r3":
    from cart.events.mutations import baseline_transpiler
    from cart.labels.ground_truth import _base_config
    from cart.manifest.circuits import build
    from cart.manifest.static_manifest import enumerate_costhet_units
    todo = [(u, build(u.circuit_family, u.n_qubits, seed=1234)) for u in enumerate_costhet_units()]
    run = lambda x: baseline_transpiler(_base_config(x[0]))(x[1])
else:
    import r5.compat  # noqa
    from r5 import items5 as I
    k, n = map(int, a.part.split("/")); SKIP = {"PX|G20261203.11|BasicSwap|low"}      # needs more than 6 GB
    todo = [i for i in json.load(open(a.items))[k::n] if i not in SKIP]
    for it in todo:
        for u in (it.split("|")[1:2] + (it.split("|")[2:3] if it.startswith("RX") else [])): I._unit(u)
        p = it.split("|")
        if p[0] == "PX" and p[3] == "low":            # lowering only prepares the input of the pass
            try: I.lowered(I._unit(p[1]))
            except BaseException as e:
                if isinstance(e, KeyboardInterrupt): raise
    run = I.run_item
if a.mode == "run":
    for x in todo:
        try: run(x)
        except Exception: bad += 1
        except BaseException as e:
            if isinstance(e, KeyboardInterrupt): raise
            bad += 1
print(a.mode, len(todo), "items, exceptions", bad, round(time.time() - t), "s")
