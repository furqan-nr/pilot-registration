# Control: do the released checks notice the fault without the developer's assertion?

25 December 2026. Rules: `RULES.md`, written and hashed before the first run (SHA-256 `d19389c896d5d288...`). One command reruns all: `python3 run_control.py`.

## Result

- With the assertion, the fix's own tests notice 15 of 15 faults.
- Without the assertion, the checks notice **8 of 15** faults, the crash check included.
- Without the crash check they notice **3 of 15**.
- 8 is below the limit of 9. By section 3 of the protocol, the report must name the expected value as a second main problem.
- The margin is one fault, and it depends on one choice. Fault 14304 is noticed when its three tests run in the order that pytest uses, and it is missed in the order of the test file, which the rules had fixed. With the pytest order the count is 9 of 15, and the limit is just reached. See "The open choice" below.

## Table

R means a Rust fault. "With assertion" gives the triggering tests that pass three times on clean and fail three times on faulty.

| Fault | Base | With assertion | Noticed without | By which check | Checks that ran and stayed silent on both sides | Reason |
|---|---|---|---|---|---|---|
| 11940 | 1.2.4 | 3 of 3 fail | no | none | determinism | The condition of the gate is lost and lands inside its definition. The result is a gate with a condition, so the exact and phase checks do not apply. Two checks (quality, state probe) stop with their own error on the faulty definition. The rule does not count that as an alarm. |
| 12637 | 1.2.4 | 1 of 1 fail | no | none | none | Clean Qiskit refuses the call with an error. Faulty Qiskit accepts it. Only the expected error shows the fault. |
| 12742 | 1.2.4 | 2 of 2 fail | yes | crash | exact, quality, global phase, state probe, determinism | `to_matrix()` of C3SXGate raises an error on the faulty side. |
| 12752 | 1.4.6 | 14 of 14 fail | yes | crash | determinism | Reading, binding or controlling the gate raises an error on the faulty side. |
| 13634 R | 1.4.6 | 3 of 3 fail | yes | crash | exact, quality, global phase, state probe, determinism | Two of three inputs panic in Rust. The third has a wrong global phase, and no check sees it, because the same installation also gives the meaning of the input gate. |
| 14304 | 2.0.3 | 3 of 3 fail | no | none | quality, performance, determinism | The plugin returns gates of the basis used before. In file order the wrong circuit is shorter than the right one, so quality is silent. The structural rule would see the wrong gates, but the released code does not run it on small circuits. |
| 14186 | 2.1.2 | 16 of 16 fail | no | none | structural, quality, performance, layout contract, layout contract v2, state probe, determinism | The circuit is right. Its name and metadata are lost. No check reads them. |
| 14330 | 2.1.2 | 8 of 8 fail | yes | crash | none | `transpile` raises an error on the faulty side. The test itself has no assertion. |
| 14363 R | 2.1.2 | 2 of 2 fail | no | none | quality, determinism | The circuit is built from a table of integers with wrong angles. There is no input circuit to compare with. |
| 14765 R | 2.1.2 | 1 of 1 fail | no | none | none | The call answers yes instead of no. There is no circuit. |
| 14716 | 2.2.3 | 1 of 1 fail | no | none | none | Two different boxes compare as equal. There is no circuit result. |
| 14728 | 2.2.3 | 116 of 116 fail | yes | quality, performance | exact, global phase, state probe, determinism | The faulty gate compiles to a correct circuit with more two-qubit gates, for example 60 instead of 36. |
| 14938 | 2.2.3 | 6 of 6 fail | yes | layout contract | exact, quality, performance, MR-1, global phase, state probe, determinism | The recorded layout leaves out the idle qubit. The contract check sees that it is not a permutation. |
| 16054 R | 2.4.2 | 1 of 1 fail | yes | crash | none | The pass panics in Rust. |
| 16362 R | 2.5.2 | 4 of 4 fail | yes | global phase, state probe | exact, quality, performance, determinism | The routed circuit has global phase 2.0 instead of 0.5. The phase check compares with the input. |

Triggering tests:

- 11940: test_conditional (1 qubit, 2 qubits), test_measure_conditional
- 12637: test_invalid_replacement_size
- 12742: test_special_cases_equivalent_to_controlled_base_gate, test_matrix
- 12752: test_params_access, test_binding_annotated_gate, test_invalid_params_access, test_mc_failure_without_annotation
- 13634: test_all_identity, test_global_phase, test_evolution_with_identity
- 14304: test_unitary_synthesis, test_plugin, test_multiple_plugins
- 14186: test_preserves_circuit_metadata
- 14330: test_stretch_integration_with_alignment
- 14363: test_iqp
- 14765: test_instruction_supported_parameters
- 14716: test_boxop_neq
- 14728: test_controlled_x, test_controlled_cx, test_create_open_controlled_mcx_gates, test_open_controlled_x_family_gates_count, test_open_controlled_mcx_gates_count
- 14938: test_complete_layout_with_idle_qubits (VF2Layout, VF2PostLayout)
- 16054: test_no_panic_on_parametervector_phase
- 16362: test_layers_ and test_serial_layers_do_not_copy_global_phase, test_preserves_global_phase, test_preserves_global_phase_when_swaps_inserted

## Each oracle

"alarm" means silent on clean three times and alarm on faulty three times. "n/a" means not applicable, and it counts as not noticed. "error in check" means that the check ran on clean and stopped with its own error on faulty.

| Fault | Base | With assertion | crash | exact | structural | quality | performance | contract | contract_v2 | mr1 | global_phase | probe | determinism | Noticed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 11940 | 1.2.4 | 3 of 3 fail | silent | n/a | n/a | error in check | n/a | n/a | n/a | n/a | n/a | error in check | silent | no |
| 12637 | 1.2.4 | 1 of 1 fail | silent | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | no |
| 12742 | 1.2.4 | 2 of 2 fail | **alarm** | silent | n/a | silent | n/a | n/a | n/a | n/a | silent | silent | silent | yes |
| 12752 | 1.4.6 | 14 of 14 fail | **alarm** | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | silent | yes |
| 13634 R | 1.4.6 | 3 of 3 fail | **alarm** | silent | n/a | silent | n/a | n/a | n/a | n/a | silent | silent | silent | yes |
| 14304 | 2.0.3 | 3 of 3 fail | silent | alarm on clean too | n/a | silent | silent | n/a | n/a | n/a | n/a | alarm on clean too | silent | no |
| 14186 | 2.1.2 | 16 of 16 fail | silent | n/a | silent | silent | silent | silent | silent | n/a | n/a | silent | silent | no |
| 14330 | 2.1.2 | 8 of 8 fail | **alarm** | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | alarm on clean too | yes |
| 14363 R | 2.1.2 | 2 of 2 fail | silent | n/a | n/a | silent | n/a | n/a | n/a | n/a | n/a | n/a | silent | no |
| 14765 R | 2.1.2 | 1 of 1 fail | silent | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | no |
| 14716 | 2.2.3 | 1 of 1 fail | silent | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | no |
| 14728 | 2.2.3 | 116 of 116 fail | silent | silent | n/a | **alarm** | **alarm** | n/a | n/a | n/a | silent | silent | silent | yes |
| 14938 | 2.2.3 | 6 of 6 fail | silent | silent | n/a | silent | silent | **alarm** | alarm on clean too | silent | silent | silent | silent | yes |
| 16054 R | 2.4.2 | 1 of 1 fail | **alarm** | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | yes |
| 16362 R | 2.5.2 | 4 of 4 fail | silent | silent | n/a | silent | silent | n/a | n/a | n/a | **alarm** | **alarm** | silent | yes |

## Counts

| Reading | Faults |
|---|---|
| With the assertion | 15 of 15 |
| Without, all checks | 8 of 15 |
| Without, no crash check | 3 of 15 |
| Only the crash check notices | 5 of 15 |
| Screen without crash (exact, structural, quality, performance) | 1 of 15 |
| Matched oracles | 2 of 15 |
| Checks that need no clean output (all but quality and performance) | 7 of 15 |
| Crash | 5 of 15 |
| Exact | 0 of 15 |
| Structural | 0 of 15 |
| Quality | 1 of 15 |
| Performance | 1 of 15 |
| Layout contract | 1 of 15 |
| Layout contract v2 | 0 of 15 |
| MR-1 | 0 of 15 |
| Global phase | 1 of 15 |
| State probe | 1 of 15 |
| Determinism | 0 of 15 |

No fault was noticed by the performance check alone. Its alarms are not reliable here. For 14728 it also raised an alarm in at least one of the three clean runs on 37 of 108 compilations. The likely cause is the load from other jobs on the machine.

## The open choice

Fault 14304 keeps the result of an earlier call. What the faulty side returns depends on which call came first in the process.

- `RULES.md` says that the inputs run in the order of the test file. Then only 1 of the 3 tests reaches the fault, and no check notices it.
- pytest sorts the tests of a class by name. This was found after the run. In that order the first call uses another basis.
- We ran this order too, with the same rule but without performance and determinism (`order_14304.py`). 3 of 5 calls then differ from clean. The quality check notices the fault, on `multiple_plugins | plugin.run 2 h,s,sdg` ({'rule': 'rule2_depth_worse', 'twoq': (0, 0), 'depth': (3, 607)}), `plugin | plugin.run h,s` ({'rule': 'rule2_depth_worse', 'twoq': (0, 0), 'depth': (3, 607)}), `unitary_synthesis | pm.run` ({'rule': 'rule2_depth_worse', 'twoq': (1, 1), 'depth': (8, 614)}).
- The pytest order is closer to the fix's own tests, because there all three tests reach the fault. The order in the rules was a poor choice.
- The rule was not changed after the result. Both numbers must be reported together.
- The alarm comes from the quality check, which compares with the output of clean Qiskit. The count of checks that need no clean output is 7 of 15 in both orders.

## Side readings

They were fixed in `RULES.md` and never enter the count.

| Reading | Faults | Which |
|---|---|---|
| S1. Same checks, run in the clean installation (no crash check) | 4 of 15 | 13634, 14728, 14938, 16362 |
| S2. Structural rule applied to every translation | 1 of 15 | 14304 |
| S3. Earlier method `oracle_power.py`, as released | 4 of 15 | 12742, 12752, 13634, 16054 |
| S3. Same, with fixtures inlined and parameters expanded | 5 of 15 | 12742, 12752, 13634, 14330, 16054 |
| S4. Any result differs from clean (the clean result is the expected value) | 15 of 15 | all |

- S1 adds one kind of alarm: for 13634, the global phase check notices the wrong phase when the clean installation gives the meaning of the gate. The fault already counts through its panic. Without the crash check, S1 finds 4 of 15.
- S2 would add 14304 to the count, also in the order of the test file. The count would then be 9 of 15.
- S3 lost all alarms except crashes. It has no quality, layout or phase check. As released it cannot read tests with parameters.
- S4 shows that every input reaches its fault, and that a comparison with a correct result would notice all of them.

## Limits and problems

- The input scripts were written by the same assistant that ran the checks, after reading the fixes and the tests.
- A property read inside an assertion was kept (section 2, rule 3). This decides no fault. The earlier method drops the whole line and finds the same five crashes.
- For 11940, two checks stopped with their own error on the faulty side only. If that counted as an alarm, the fault would be noticed and the count would be one higher.
- "Four-oracle screen" is read as exact, structural, quality and performance (`ground_truth.py`). Another script (`label_cohort.py`) uses output, quality, state probe and layout contract v2. All of these ran, so the count is the same for both readings.
- The earlier study with removed assertions is in `o_qiskit-change-targeted-testing/qdiscover`, not in Fault-matched-Oracles. Its stored numbers (10 of 15 and 5 of 11) were not found on this machine and could not be compared.
- For 14304 no check that compares with the input can work, because the plugin only approximates. The exact check and the state probe raise an alarm on clean Qiskit too.
- For 16362 and 14938, the exact check raises an alarm on clean Qiskit for some inputs, because a single pass does not record or apply its layout. These inputs were not counted.
- The first run of the tests of 14186 failed to load on both sides, because the test file uses `unittest.mock` without importing it. The option `-p unittest.mock` was added and the run repeated.
- The whole test files of 14728 and 14304 were not run, because they take more than 15 minutes each. The rules ask only for the triggering tests.
- Python packages for the tests (pytest 8.4.2, ddt and others) are in `extra/`. The interpreters were not changed.
- The process limit was 3600 seconds for 14304 and 600 seconds for all others. No run was stopped by it.
- All faults are development material. No number here is a confirmation.
