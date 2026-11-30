# Long task report

| arm | stage | n | hidden pass rate | old-suite failures (regression) | new-feature failures | cost US$ | minutes | calls before first write | interventions |
|---|---|---|---|---|---|---|---|---|---|
| lean | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.63 ± 0.09 | 3.9 ± 0.8 | 15.7 ± 10.5 | 0.0 ± 0.0 |
| lean | 2 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.32 ± 0.01 | 1.8 ± 0.6 | 15.0 ± 1.7 | 0.0 ± 0.0 |
| lean | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.33 ± 0.14 | 2.3 ± 1.0 | 16.7 ± 7.2 | 0.0 ± 0.0 |
| workbench | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.51 ± 0.09 | 2.8 ± 0.6 | 9.7 ± 8.1 | 0.0 ± 0.0 |
| workbench | 2 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.36 ± 0.01 | 1.6 ± 0.1 | 16.7 ± 1.5 | 0.0 ± 0.0 |
| workbench | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.17 ± 0.02 | 0.7 ± 0.3 | 5.3 ± 1.5 | 0.0 ± 0.0 |

Runs whose stop reason is not `finished`:

| runs | run | stage | spec mentions the stage's changes | re-entry blocks so far | cost US$ |
|---|---|---|---|---|---|
| runs-long-v2 | long-lean-r1 | 2 | yes | 1 | 0.32 |
| runs-long-v2 | long-lean-r1 | 3 | yes | 2 | 0.25 |
| runs-long-v2 | long-lean-r2 | 2 | yes | 1 | 0.31 |
| runs-long-v2 | long-lean-r2 | 3 | yes | 2 | 0.50 |
| runs-long-v2 | long-lean-r3 | 2 | no | 1 | 0.33 |
| runs-long-v2 | long-lean-r3 | 3 | yes | 2 | 0.25 |
| runs-long-v2 | long-workbench-r1 | 2 | yes | 1 | 0.37 |
| runs-long-v2 | long-workbench-r1 | 3 | no | 1 | 0.19 |
| runs-long-v2 | long-workbench-r2 | 2 | yes | 1 | 0.35 |
| runs-long-v2 | long-workbench-r2 | 3 | no | 1 | 0.17 |
| runs-long-v2 | long-workbench-r3 | 2 | yes | 1 | 0.37 |
| runs-long-v2 | long-workbench-r3 | 3 | no | 1 | 0.15 |
