"""Recorder handed to the input scripts. A script describes units. Each kept library call goes through Kit.call.

    k.call(label, fn, inp=..., compile=..., basis=..., cmap=..., bind=...)
        fn       runs the call and returns its result
        inp      the input that the result must equal (circuit, DAG, gate or matrix), only for a translation (RULES.md section 3)
        compile  True for transpile, a pass manager, a pass or a plugin (the performance oracle applies)
        basis, cmap   options that the test itself gives to the call
        bind     values that the test itself gives to free parameters, by name
        may_raise     the test wraps this call in assertRaises
    k.see(label, value)   a property that the test reads (kept, never judged by a check)"""
import contextlib, time, traceback

class Stop(BaseException): pass

class Kit:
    def __init__(self, on_call=None): self.calls, self.unit_name, self.test, self.on_call = [], None, None, on_call
    @contextlib.contextmanager
    def unit(self, name, test):
        self.unit_name, self.test = name, test
        try: yield
        except Stop: pass
        except (KeyboardInterrupt, SystemExit): raise
        except BaseException as e:           # building the input failed outside a kept call
            self._add("(building the input)", None, e, 0.0, {})
    def _add(self, label, out, exc, dt, kw):
        fr = [f"{f.filename.split('site-packages/')[-1]}:{f.lineno}:{f.name}" for f in traceback.extract_tb(exc.__traceback__) if "/qiskit/" in f.filename][-1:] if exc else None
        self.calls.append(dict(unit=self.unit_name, test=self.test, label=label, out=out, exc=f"{type(exc).__name__}: {str(exc)[:300]}" if exc else None, frame=fr, t=dt, **kw))
        if self.on_call: self.on_call(self.calls[-1])
    def call(self, label, fn, inp=None, compile=False, basis=None, cmap=None, bind=None, may_raise=False):
        kw = dict(inp=inp, compile=compile, basis=basis, cmap=cmap, bind=bind, may_raise=may_raise); t = time.process_time()
        try: out = fn()
        except (KeyboardInterrupt, SystemExit): raise
        except BaseException as e:           # a Rust panic is a BaseException
            self._add(label, None, e, time.process_time() - t, kw)
            if may_raise: return None
            raise Stop()
        self._add(label, out, None, time.process_time() - t, kw); return out
    def see(self, label, value): self._add("see " + label, value, None, 0.0, dict(inp=None, compile=False, basis=None, cmap=None, bind=None, may_raise=False))

def main(units):
    """Run a script alone: prints every call and its outcome. No check is made."""
    import warnings; warnings.filterwarnings("ignore")
    k = Kit(); units(k)
    for c in k.calls: print(f"{c['unit']:34s} {c['label']:34s} {'RAISED ' + c['exc'][:110] if c['exc'] else type(c['out']).__name__}")
