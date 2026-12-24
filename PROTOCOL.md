# Pilot protocol: where known compiler faults are lost, and whether component input helps test generation

Written and approved on 24 December 2026. Amendment 1 was written on the same day, after the tracer calibration and before any decision fault was traced. Pilot dates: 28 December 2026 to 10 January 2027.

## 1. Purpose

The pilot decides whether the main study continues, changes direction or stops. All its faults are already known to the authors. No pilot number may be reported as confirmation. It is development work.

- Part A asks where known real faults are lost: Reach, Trigger, Propagate or Reveal.
- Part B asks whether tests written from the source of one component find more known faults than the best existing tests, and whether the names in the component are enough.

## 2. Rules that protect unseen faults

1. `studied_faults.csv` lists 557 Qiskit numbers that were tested, coded or read in earlier studies. 242 were tested or coded and 315 had a title or text read. None can be a fresh fault.
2. From 24 December 2026, nobody in the study reads titles, descriptions, tests or changes of new Qiskit fixes. Replies to issues that the authors filed are allowed.
3. Fresh faults are found only with `select_fresh_faults.py`. It prints numbers and counts.
4. A fix that answers an issue filed by the authors is not fresh.
5. If a fix is seen by accident, its number is added to the list with the date. Numbers are never removed.
6. The rules also apply to every software assistant that is used.

## 3. Part A: loss map

### Faults

- Calibration: 15 faults with a known result. They do not count for the decision. Results are in `calibration/`.
- Decision: 15 faults drawn from the 43 active faults of fault set 2 with Python's `random.Random(20261228).sample` on the sorted list.

| Qiskit base | Decision faults |
|---|---|
| 1.2.4 | 11940, 12637, 12742 |
| 1.4.6 | 12752, 13634 (Rust) |
| 2.0.3 | 14304 |
| 2.1.2 | 14186, 14330, 14363 (Rust), 14765 (Rust) |
| 2.2.3 | 14716, 14728, 14938 |
| 2.4.2 | 16054 (Rust) |
| 2.5.2 | 16362 (Rust) |

Known before the pilot: the existing suite detected 12752, and it changed an output for 16362 without an alarm. So 14 of the 15 were missed.

### Tests

The 116 circuit units for calibration. The frozen existing suite for the decision faults.

### Four questions

A fault is lost at the first "no".

| Link | "Yes" when |
|---|---|
| Reach | At least one test runs a changed line, in the fixed or in the faulty version |
| Trigger | With the same input, the changed function returns a different value or error in the two versions |
| Propagate | The final output of the test differs from every clean run |
| Reveal | A check raises an alarm that survives the existing validation rule |

Write "unknown" when the tracer cannot see the answer. Do not guess.

### Control

Take the input from each fix's own test and remove the developer's assertion. Run it through the four-oracle screen and the matched oracles, and record which check notices the fault. Then repeat with the assertion.

### Decision

Count the 14 missed decision faults.

| Lost at Reach or Trigger | Decision |
|---|---|
| 9 or more of 14 | Go |
| 6 to 8 of 14 | Finish the full map before deciding |
| 5 or fewer of 14 | Stop and rethink. The checks are the main problem |

- "Unknown" does not count as lost at Reach or Trigger. With more than three unknowns, the tracer is repaired first.
- With 14 faults the uncertainty is large. Nine of 14 has a 95% interval of 39 to 84%.
- The control does not decide go or stop. If it notices fewer than 9 of 15 faults, the report must name the expected value as a second main problem.

## 4. Part B: generation on 44 known faults

| Arm | What the model receives | Sessions |
|---|---|---|
| Source | The component's source files as they were before the fix | 3 per fault, 132 in all |
| Name | The file paths and public names of the same component, no code | 3 per fault, 132 in all |
| Existing tests | Nothing. Results exist: 3 of 44 faults found by the best suite, 0 by mutated tests | none |

- Model: `claude-opus-5-5`, as in the earlier runs. If it is not available, stop.
- Prompts: `generation/PROMPT_SOURCE.md` is the earlier plain prompt with one change, exactly five programs instead of three to six. `generation/PROMPT_NAME.md` replaces the code with names. All 88 built prompts are fixed in `generation/PROMPTS.sha256`.
- Order: `generation/SESSION_ORDER.json`, 264 sessions in one random order, seed 20261228. All programs are hashed before any of them runs.
- Detection: the existing rule. No alarm on the null build, 20 identical clean runs, and three alarms in three faulty runs. A fault counts if at least one of its three sessions finds it.
- Triage: draw 40 programs of the source arm that fail on clean Qiskit, at random. For each, record the minutes spent and one label: new defect, known defect, wrong test or unresolved.

### Decision

Net lead means faults found only by the source arm, minus faults found only by the existing tests.

| Result | Decision |
|---|---|
| Source finds at least 10 of 44, and the net lead is at least 6 | Go |
| Net lead of 4 or 5, or fewer than 10 found | Continue only if at least 60 fresh active faults are likely |
| Net lead under 4 | Stop Part B and publish the loss map alone |

This go value is easy to reach. One earlier run of the plain prompt found 12 of 44, with a net lead of 9. The open questions are the name arm and the triage time.

Wording rule: if the name arm finds as many faults as the source arm, or at most two fewer, the main claim speaks of the component's location and not of its source code.

## 5. Amendment 1

Reason: calibration showed that some definitions were not exact enough. No decision fault had been traced. The numbers in both decision tables are unchanged.

1. **Reach is recorded twice**, for the changed function and for a changed line. The line decides. The first text allowed a function probe for Rust. Rust lines are now measured with compiler coverage, and lines that run only while the test input is being built are not counted.
2. **The known calibration answer is about functions.** The changed function ran for all 15 faults. A changed line ran for 10.
3. **Trigger for Python** is observed at the changed function, by its return value or error and the state of its arguments after the call.
4. **Trigger for Rust** is observed at the pass boundary, which is weaker. If a changed line ran and no pass boundary differs, the answer is "no" only when the changed function is the entry function of the pass, so that its result is the pass result. In every other case the answer is "unknown". This rule makes "go" harder to reach.
5. **Two controls are required for every Qiskit base** before its faults are traced: a null control that must show no difference, and at least one input with a known difference that the tracer must see.
6. **A group build** of several Rust faults may be used only to show that nothing differs. If anything differs, the group is split until single faults are separated.

## 6. Files

`SHA256SUMS` holds the hash of every file here except itself. Nothing in Part B is generated before this folder is public.
