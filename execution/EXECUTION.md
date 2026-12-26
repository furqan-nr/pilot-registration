# Part B: how the programs are run and judged

Written on 26 December 2026, while the generation sessions were still running and before any program of Part B was read or run. `PROTOCOL.md` is unchanged. This file fixes the details that it leaves open.

## Order of work

1. All 264 sessions finish.
2. `collect.py` writes `programs_source.jsonl` and `programs_name.jsonl` and prints their hashes.
3. `PROGRAMS.sha256` is published.
4. `make_notebooks.py` builds one Kaggle notebook per arm. `run_arm.sh` runs the pipeline of the earlier study on the same 19 installations.
5. `decide.py` applies the decision table.
6. `draw_triage.py` draws the 40 failing programs of the source arm.

## Details fixed here

- **Parsing:** the parser of the earlier study. It reads all 44 answers of the earlier plain-prompt arm exactly as before.
- **Number of programs:** only the first five programs of a session count. A session with fewer keeps what it has.
- **Rejected sessions:** a session that opened anything except its prompt counts as zero programs and is not repeated.
- **Partly read prompts:** a session that read only a part of its prompt counts, as in the earlier study. The number is reported per arm.
- **Own programs:** a fault counts only through programs that were written for it. A fault that is found only by programs for another fault is reported apart.
- **Confirmation:** every alarming program is run again. The earlier study repeated at most three per kind of alarm. With three sessions per fault that limit could drop a detection. In the earlier plain-prompt arm it left out two alarms, without effect on the count.
- **Existing tests:** the best existing suite found 16834, 17318 and 17359.
- **Overlap in the decision table:** a net lead under 4 is checked first, then "go", and everything else is the middle row.
- **Check of the scripts:** on the results of the earlier plain-prompt arm, `decide.py` gives 12 of 44 and a net lead of 9, as published in the protocol.

## Triage of 40 failing programs

A program fails on clean Qiskit if it does not run to its end, or if at least one of its checks is not passed. In the earlier plain-prompt arm this was 62 of 220 programs (28%). The draw uses the seed 20261228.

For each program, start a timer, read the program, find the cause, stop the timer, and write one label:

| Label | Meaning |
|---|---|
| new defect | Clean Qiskit is wrong, and no Qiskit issue describes it. A documented promise or a plain contradiction is named |
| known defect | Clean Qiskit is wrong, and an issue or a fix already describes it |
| wrong test | The program expects something that Qiskit does not promise, or it does not run for a reason of its own |
| unresolved | No answer after 30 minutes |

- The search for known issues uses words of the failing behaviour. No new Qiskit fix is opened. If the search shows one, its number is added to the list of studied faults.
- A second person labels 15 of the 40 without seeing the first labels. The 15 are the first 15 rows.
- The report gives the median minutes, the number of each label and the agreement.
