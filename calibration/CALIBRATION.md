# Tracer calibration, 24 December 2026

Fifteen real faults with a known result were used. Earlier work showed that the changed code ran for all 15 and that no output changed. Tests: the 116 released circuit units. Base: Qiskit 2.6.1. One thread. These faults do not count for the pilot decision.

| Question | Result |
|---|---|
| Two runs of the same installation give the same record | yes, 116 units and 5,085 pass boundaries |
| A copied installation without a fault gives the same record (null control) | yes |
| Our own clean build gives the same record as the released wheel | yes |
| A changed line ran | 10 of 15 faults (3 of 5 Python, 7 of 10 Rust) |
| Changed function returned something different, Python faults | 0 of 5 |
| Any pass boundary differed, Rust faults, all ten reverted in one build | 0 of 5,085 |
| Any final output differed | 0 of 15 |

| Changed line ran | Faults |
|---|---|
| Yes | 14943, 15623, 16988 (Python). 16153, 16402, 16476, 16599, 16752, 16963, 17163 (Rust) |
| No | 13945, 16637 (Python). 16283, 16656, 16884 (Rust) |

## Positive control

The tracer must see a difference when there is one. Inputs built earlier from the fixes' own tests were run on the clean and faulty builds.

| Fault | Inputs with a different output |
|---|---|
| 17163 | 9 of 29 |
| 13945 | 6 of 15 |
| 16402 | 4 of 8 |
| 16153 | 2 of 8 |
| 16599 | 2 of 3 |
| 16884 | 1 of 1 |
| 16656 | 0 of 1 |

Six of the seven tested faults show a difference.

## What the known result means

"The changed code ran for all 15" is true for functions. It is not true for lines. In five faults the function ran and no changed line did.

## Three errors found and corrected during calibration

1. A patch carries the line numbers of the commit it came from. In the 2.6.1 source they are shifted, for example from 106 to 110. Line numbers are now taken from the source tree under test, and a check compares the text of each line.
2. The first group build reused old compiled objects and was byte for byte the clean build. Changed source files are now touched before the build, and the two libraries must differ.
3. One coverage profile was read before its run had finished. It is now read only after the run ends.

## Limits

- The ten Rust faults were reverted together. No difference in the group means no difference was seen for the group. Two faults could in principle cancel each other.
- Fault 16963 is a deadlock that needs several threads. One thread cannot trigger it.
- Each Rust result at a pass boundary cannot separate a fault that was not triggered from one whose effect was lost inside the pass.
