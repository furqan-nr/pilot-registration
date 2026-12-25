"""Positive control: run the input of the fix's own test, without assertion, under the tracer."""
import contextlib, importlib.util, os, pathlib
fid = os.environ["PC_FID"]; f = pathlib.Path(f"/work/suite/control/inputs/{fid}.py")
class K:
    stop = Exception
    @contextlib.contextmanager
    def unit(self, *a, **k):
        try: yield True
        except Exception as e: print("unit", a[0], type(e).__name__, str(e)[:80])
    def call(self, name, fn, *a, **k): return fn()
    def __getattr__(self, n): return lambda *a, **k: a[1]() if len(a) > 1 and callable(a[1]) else (a[-1] if a else None)
s = importlib.util.spec_from_file_location("inp", f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.units(K())
