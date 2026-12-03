# Relevant-mutant catch rate (Phase 9, experiment 2)

Produced by `runner/relevant.py` on the stage 5 snapshot of each run; the control by `runner/relevant_control.py` (suite with no mutant, 8 times on the original code and 8 on the code rewritten by `ast.unparse`). Runs that did not reach stage 5 are absent.

| runs | arm | n | catch rate per run (mean ± sd) | pooled: caught / relevant | relevant per run | plain mutation score |
|---|---|---|---|---|---|---|
| runs-hard | baseline | 3 | 0.76 ± 0.07 | 44 / 58 | [19, 18, 21] | 0.61 ± 0.03 |
| runs-hard | workbench | 3 | 0.78 ± 0.11 | 49 / 63 | [21, 25, 17] | 0.68 ± 0.14 |
| runs-hard | lean | 3 | 0.93 ± 0.03 | 54 / 58 | [19, 22, 17] | 0.73 ± 0.09 |
| runs-hard-haiku | baseline | 3 | 1.00 ± 0.00 | 49 / 49 | [16, 14, 19] | 0.88 ± 0.05 |
| runs-hard-haiku | workbench | 2 | 0.97 ± 0.05 | 33 / 34 | [19, 15] | 0.88 |
| runs-hard-haiku | lean | 2 | 1.00 ± 0.00 | 41 / 41 | [22, 19] | 0.86 ± 0.06 |

## Per run

| round | run | caught / relevant | rate | mutants not relevant but caught | hidden tests kept (of 109) | agent tests dropped | control failures (of 16) |
|---|---|---|---|---|---|---|---|
| Haiku | hard-baseline-r1 | 16 / 16 | 1.00 | 7 / 9 | 67 | 0 | 0 |
| Haiku | hard-baseline-r2 | 14 / 14 | 1.00 | 5 / 11 | 96 | 0 | 6 |
| Haiku | hard-baseline-r3 | 19 / 19 | 1.00 | 0 / 6 | 109 | 0 | 0 |
| Haiku | hard-lean-r1 | 22 / 22 | 1.00 | 1 / 3 | 106 | 0 | 0 |
| Haiku | hard-lean-r3 | 19 / 19 | 1.00 | 0 / 6 | 108 | 0 | 1 |
| Haiku | hard-workbench-r1 | 19 / 19 | 1.00 | 4 / 6 | 106 | 0 | 0 |
| Haiku | hard-workbench-r2 | 14 / 15 | 0.93 | 8 / 10 | 106 | 0 | 2 |
| Sonnet | hard-baseline-r1 | 13 / 19 | 0.68 | 0 / 6 | 109 | 0 | 0 |
| Sonnet | hard-baseline-r2 | 14 / 18 | 0.78 | 1 / 7 | 109 | 0 | 0 |
| Sonnet | hard-baseline-r3 | 17 / 21 | 0.81 | 1 / 4 | 109 | 0 | 0 |
| Sonnet | hard-lean-r1 | 17 / 19 | 0.89 | 1 / 6 | 109 | 0 | 0 |
| Sonnet | hard-lean-r2 | 21 / 22 | 0.95 | 0 / 3 | 109 | 1 | 0 |
| Sonnet | hard-lean-r3 | 16 / 17 | 0.94 | 1 / 8 | 109 | 0 | 0 |
| Sonnet | hard-workbench-r1 | 19 / 21 | 0.90 | 0 / 4 | 109 | 0 | 0 |
| Sonnet | hard-workbench-r2 | 17 / 25 | 0.68 | 0 / 0 | 101 | 0 | 0 |
| Sonnet | hard-workbench-r3 | 13 / 17 | 0.76 | 0 / 8 | 109 | 0 | 0 |
