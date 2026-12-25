# Rules of the control

Written on 24 December 2026, before any input script or check was run on any of the 15 faults. The fixes and their tests had been read, and earlier studies had reported that fault 12752 was detected and that 16362 changed an output. No result of this control was known.

## 1. Question

Take the input from each fix's own test, remove the developer's assertion, and see which released check notices the fault. Then repeat with the assertion.

## 2. Input

1. All triggering tests of a fault are used, with all parameter rows that trigger. The list is `results/r5/posthoc/fix_test_validation.json` of the R4 repository. The tests are read at the fix commit.
2. The comparison and the expected value are removed. Everything that exists only to build the expected value is removed. `Operator(...)` around a result is a check by the developer and is removed too.
3. A library call or property read on the object under test stays, even when the test writes it inside an assertion. Examples: `gate.to_matrix()`, `gate.definition`, `target.instruction_supported(...)`, `node1 == node2`.
4. `assertRaises` is an assertion. The call inside it stays and may raise or not.
5. The units of a fault run in one fresh interpreter, in the order of the test file.

## 3. Which calls can be judged

A call is a **translation** when its contract says that the result does the same as its input. These are: `transpile`, a pass manager, a single pass, a synthesis plugin, a gate turned into its definition, and a gate turned into its matrix. Only these have an input that a check can use as reference.

- A gate as input is put alone into a circuit. A matrix as input becomes a `UnitaryGate`. This is the method of `cart/posthoc/r3_triggers.py`.
- A result that is a DAG is converted to a circuit.
- Free parameters are bound to the values that the test itself uses, on input and output. If the test gives no value they stay free, and a check that needs numbers is not applicable.
- Every other call (building a circuit from a table or an operator, `control`, `repeat`, binding, layers, a query, a comparison) has no input that its result must equal. The checks that need a reference are not applicable to it.
- The clean output is never used as the reference, except in quality and performance, which are defined that way.

## 4. Checks

All check code is imported from the released repositories and is not changed.

**Four-oracle screen** (`cart/src/cart`, defined in `labels/ground_truth.py` and named "the reference screen" in `obsaware/mutations.py`)

| Oracle | Code | Alarm |
|---|---|---|
| Exact | `check_semantic`, exact tier | not equivalent to the input up to global phase |
| Structural | `check_semantic`, structural tier | gate outside the basis, or two-qubit gate off the coupling map. The released code uses this tier only when the exact tier does not apply |
| Quality | `evaluate_quality` against the clean output | released rule, 10% more two-qubit gates or depth. Applies to every call that returns a circuit |
| Performance | `screen_performance` (3 runs, 20%), and then `confirm_performance` (7 runs) | both must say yes. Applies to `transpile`, pass managers, passes and plugins |

**Matched oracles**

| Oracle | Code | Alarm |
|---|---|---|
| Layout contract | `check_contracts` of Fault-matched-Oracles, and `contract_v2` of obsaware, its later version | any violation. Needs a recorded layout |
| MR-1 | `check_permutation_consistency` | relation violated. Needs a recorded layout |
| Global phase | `check_global_phase` | phase not preserved |
| State probe | `state_probe` of obsaware (record and phase) | record or phase wrong |
| Determinism | fingerprint of obsaware, hash seeds 0, 1, 2, 7 and 13, and 10 calls per process, as in `determinism_eval_v2.py`. If one pass over the units of a fault takes more than 10 CPU seconds on clean, 3 calls per process | more than one distinct result |

**Crash check.** An uncaught exception, a panic, a dead interpreter or no end within 600 seconds, inside a kept call.

A check that raises an error of its own is "not applicable" for that unit, as in `r4/reveal/checks.py`. It is noted.

## 5. Where the checks run

Each check runs inside the installation under test, as in the scripts of Fault-matched-Oracles and in `oracle_power.py`. The meaning of the input is then computed by the same installation. Computing it with the clean installation would bring in the correct answer from outside.

## 6. When a check notices

1. One extra clean run gives the reference for quality and performance.
2. Then three clean runs and three faulty runs, each in a fresh interpreter.
3. A check notices a fault when, for at least one unit, it is silent in all three clean runs and alarms in all three faulty runs of that unit.
4. Silent means that the check ran and did not alarm. A check that could not run on clean cannot notice.
5. If an exception is what clean Qiskit does by design, the crash check is not silent on clean and cannot notice.
6. For determinism, one run is the whole set of hash seeds.

## 7. Verdict per fault

- **Yes**: at least one check of the screen, one matched oracle or the crash check notices. The crash check belongs to the screen, because its first label is "compilation failure".
- **No**: none does. A check that is not applicable has not noticed.
- **Unknown**: the test does not reproduce on this machine, the input script could not be run, or three repeats disagree and nothing else notices.

Two counts are given: with the crash check, and without it. The count with the crash check is compared with 9 of 15.

## 8. With the assertion

The triggering tests of the fix run on clean and on faulty, three times each, on the test tree of the base with the test files of the fix, as in `validate_fix_tests.py`. The assertion notices the fault when at least one triggering test passes three times on clean and fails three times on faulty.

## 9. Side readings, fixed now, never part of the count

- **S1** The same checks run in the clean installation on the stored input and output, as in the R5 sessions.
- **S2** The structural rule applied to every translation, also where the exact tier applies.
- **S3** The earlier method, `qdiscover/tools/oracle_power.py`: automatic removal of assertions, and its checks semantic, reuse, params, crash and hang. Two settings: as released, and with fixtures inlined and parameters expanded.
- **S4** Plain comparison of every result with the clean result. It shows that the input reaches the fault. It is not a check without expected value, because the clean result is the expected value.
