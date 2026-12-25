# Part A: loss map of the 15 decision faults

25 December 2026. Protocol: `PROTOCOL.md`, published on 24 December 2026 before any decision fault was traced (commit a5ccd2d). All 15 faults were known before. This is development work and confirms nothing.

## Result

Of the 14 faults that the suite missed, **9 are lost at Reach or Trigger**. The limit for "go" is 9. **The decision for Part A is go, and it is exactly at the limit.** This is the strictest reading of the protocol. If two phases that differ by a full turn count as equal, the count is 10 (note 6).

| Lost at | Faults | Count of 14 |
|---|---|---|
| Reach | 11940, 12742, 14304, 14363, 14716 | 5 |
| Trigger | 12637, 14330, 14728, 14938 | 4 |
| Unknown by the frozen rule | 13634, 14765 | 2 |
| Propagate | 14186, 16054 | 2 |
| Reveal | 16362 | 1 |

9 of 14 is 64%, with a 95% interval of 39 to 84%. The two unknown faults are not counted as lost at Reach or Trigger. Reading their code suggests that they belong there, which would add two. That reading does not enter the decision.

## Each fault

"Items" are tests of the frozen suite that succeed on clean Qiskit.

| Fault | Base | Items | Items that ran a changed line | Items where the changed function gave a different result | Output differs | Lost at |
|---|---|---|---|---|---|---|
| 11940 | 1.2.4 | 24,702 | 0 | not needed | no | Reach |
| 12637 | 1.2.4 | 24,702 | 1,528 | 0 | no | Trigger |
| 12742 | 1.2.4 | 24,702 | 0 (see note 1) | not needed | no | Reach |
| 12752 | 1.4.6 | 27,200 | detected by the suite | | yes | not lost |
| 13634 (Rust) | 1.4.6 | 27,200 | only a line whose comment changed | not visible | no | unknown (note 2) |
| 14304 | 2.0.3 | 26,546 | 0 | not needed | no | Reach |
| 14186 | 2.1.2 | 27,242 | 1,397 | 1,397 | no | Propagate |
| 14330 | 2.1.2 | 27,242 | 454 | 0 | no | Trigger |
| 14363 (Rust) | 2.1.2 | 27,242 | 0 | not needed | no | Reach |
| 14765 (Rust) | 2.1.2 | 27,242 | only a rewritten line with the same meaning | not visible | no | unknown (note 2) |
| 14716 | 2.2.3 | 28,256 | 0 | not needed | no | Reach |
| 14728 | 2.2.3 | 28,256 | 194 | 0 | no | Trigger |
| 14938 | 2.2.3 | 28,256 | 1,071 | 0 | no | Trigger |
| 16054 (Rust) | 2.4.2 | 30,177 | 1,598 items call the pass | 4, by a phase of exactly 2 pi | no | Propagate (note 6) |
| 16362 (Rust) | 2.5.2 | 30,693 | known from the registered run | | yes, no alarm | Reveal |

"Output differs" comes from the registered sessions, which compare with 20 more clean runs.

## Notes on single faults

1. **12742.** The fix adds a decorator to a class, so no changed line lies inside a function. The tracer watched the method that the decorator creates. No item asked for it. If one says instead that the changed lines run at import, the fault is lost at Trigger. The count is the same.
2. **13634 and 14765.** Amendment 1 says "unknown" when a changed Rust line ran, nothing differs, and the changed function is not the entry of a pass. No pass boundary was recorded for these two, so "nothing differs" rests on the final outputs. In 13634 the only such line differs in a comment. In 14765 it is `let py = _operation_class.py()`, which ran 423 times, and an edited argument list. The lines that hold the faults never ran. The inputs of the fixes' own tests do run them.
3. **12637.** The fix adds a guard. The guard was checked in 1,528 items and never fired. The recorder saw differences in 37 items, and in 35 between two clean installations. All 11 items that differed only on the faulty side also vary between clean runs. So this is noise.
4. **14186.** The function loses the name and metadata of the circuit. The pass manager puts the name back at the end. The test circuits have no metadata, and the frozen fingerprint reads neither. In single-pass items the automatic name of the output does differ, and no check reads it.
5. **14938.** 84 items needed the new code. The old code fills the same positions through a later call, so the result is the same in all 1,071 items. A first trace showed 20 differences. They came from a restart of the process, which shifted automatic circuit names. The digest was corrected and all three runs were repeated.
6. **16054.** The changed function is the entry of its pass, and 1,598 items with 4,936 calls were compared. In 79 more items the phase differs only by rounding, at most 2.8e-14. In 4 items it differs by 2 pi, for example 0 and 6.283. That is the same angle but not the same number. The protocol says "a different value" and gives no tolerance, so the strict answer is that the fault was triggered. The other reading was considered only after the data were seen. Two clean installations show no phase difference at all.
7. **14304.** The changed method is a synthesis plugin that the suite never selects.

## Controls

| Control | Result |
|---|---|
| Clean results equal the registered record | 99.2% to 99.5% of items on the four Python bases |
| Null control, Python faults | no difference in calls for 14186, 14330, 14728 and 14938. **35 of 1,528 items differ for 12637**, see note 3 |
| Null control, 16054 | phase equal in all 1,598 items. The circuit differs in 4 items, because its input already differed |
| Fix's own input, line seen | 9 of 9 traced Python faults and 4 of 4 traced Rust faults |
| Fix's own input, different function result seen | 9 of 9 traced Python faults |
| Overlays equal the registered hashes | 10 of 10 Python faults |
| Calibration repeated without hashing of results | same 7 of 10 Rust faults reached |

## Control with and without the developer's assertion

| Reading | Faults noticed, of 15 |
|---|---|
| With the assertion | 15 |
| Without the assertion, all checks | 8 |
| Without the assertion and without crashes | 3 |

8 is below 9, so **the expected value is a second main problem**. The margin is one fault. Fault 14304 is noticed if its three tests run in the order of pytest, and missed in the order of the test file, which the rules had fixed. The count is then 9 of 15. Both numbers must be reported. Details are in `control/CONTROL.md`.

## Deviations and limits

1. 12752 and 16362 were not traced. The registered runs already show that the suite detects the first and changes an output for the second.
2. The number of trials of the Sabre passes depends on the machine. `QISKIT_NUM_PROCS=2` reproduces the registered results and was set after an independent review of the tracer. Base 2.0.3 was run again.
3. One item (BasicSwap on G20261203.11) needs more than 6 GB and was left out on 1.4.6, 2.1.2 and 2.2.3.
4. Amendment 1 asks for a null control without any difference and a positive control on every base, before tracing. This was not fully met. The positive controls ran after most of the tracing. The null control for 12637 is not clean. No separate null installation was made for 2.0.3 and 1.4.6. On 2.0.3 the changed function never ran, and 13634 on 1.4.6 is counted as unknown.
5. Reach was measured on the fixed side for all items. The faulty side was run on the items that ran a changed line. Rust lines were measured on the fixed side only. The fixes of 14363, 14765, 13634 and 16054 change code inside functions that exist on both sides.
6. Items that fail on clean Qiskit are not part of the count. They are 24 to 32% of the suite.
7. The digest used in the calibration did not read circuit names and metadata. The digest used here does.
8. The tracer was extended for this suite after publication. The definitions and the decision table were not changed.
9. One Qiskit number, 16336, was missing in `studied_faults.csv`. It was found in an older study file and is added in `studied_faults_v2.csv` by rule 5.
10. An independent check recomputed this report from the raw data. It found the errors behind notes 5 and 6 before publication.
