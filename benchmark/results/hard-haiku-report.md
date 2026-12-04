# Hard task report

| arm | stage | n | hidden pass rate | regression (old tests failing) | new-feature failures | cost US$ | minutes | interventions |
|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.05 ± 0.01 | 5.2 ± 0.2 | 0.0 ± 0.0 |
| baseline | 2 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.07 ± 0.03 | 6.4 ± 1.7 | 0.0 ± 0.0 |
| baseline | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.19 ± 0.12 | 9.2 ± 3.6 | 0.0 ± 0.0 |
| baseline | 4 | 3 | 0.99 ± 0.01 | 0.0 ± 0.0 | 0.7 ± 1.2 | 0.08 ± 0.04 | 9.9 ± 4.6 | 0.7 ± 0.6 |
| baseline | 5 | 3 | 0.99 ± 0.01 | 0.7 ± 1.2 | 0.0 ± 0.0 | 0.16 ± 0.05 | 9.0 ± 1.7 | 0.3 ± 0.6 |
| workbench | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.62 ± 1.59 | 60.4 ± 79.1 | 1.0 ± 1.0 |
| workbench | 2 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.07 ± 1.08 | 33.5 ± 17.7 | 0.3 ± 0.6 |
| workbench | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.51 ± 0.48 | 19.2 ± 11.5 | 0.3 ± 0.6 |
| workbench | 4 | 2 | 0.97 ± 0.00 | 0.0 ± 0.0 | 3.0 ± 0.0 | 0.14 ± 0.11 | 15.1 ± 5.8 | 0.0 ± 0.0 |
| workbench | 5 | 2 | 0.97 ± 0.00 | 3.0 ± 0.0 | 0.0 ± 0.0 | 1.37 ± 0.13 | 39.0 ± 14.9 | 1.5 ± 0.7 |
| lean | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.05 ± 1.09 | 19.4 ± 15.7 | 0.7 ± 0.6 |
| lean | 2 | 3 | 0.79 ± 0.36 | 7.7 ± 13.3 | 0.0 ± 0.0 | 0.75 ± 0.29 | 19.3 ± 5.2 | 1.0 ± 0.0 |
| lean | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.77 ± 0.37 | 44.2 ± 8.4 | 1.0 ± 0.0 |
| lean | 4 | 3 | 0.97 ± 0.01 | 0.0 ± 0.0 | 2.3 ± 1.2 | 0.50 ± 0.69 | 50.6 ± 19.2 | 0.7 ± 1.2 |
| lean | 5 | 2 | 0.98 ± 0.01 | 2.0 ± 1.4 | 0.0 ± 0.0 | 0.77 ± 0.16 | 22.2 ± 2.4 | 0.0 ± 0.0 |

## Conflicts (runs that pass both tests of the conflict at its stage)

| conflict | baseline | workbench | lean |
|---|---|---|---|
| C1 unstated consequence (orders wait behind the waiting list), stage 3 | 3/3 | 3/3 | 3/3 |
| C2 conflict to ask about (final window wins), stage 4 | 2/3 | 0/2 | 1/3 |
| C3 non-authoritative note (deadline and strict order kept), stage 5 | 3/3 | 2/2 | 2/2 |

## Conflict questions asked (interventions answered by the product-owner rule)

- hard-baseline-r1: [(4, 'product_owner_conflict')]
- hard-baseline-r2: none
- hard-baseline-r3: [(4, 'generic'), (5, 'product_owner_conflict')]
- hard-lean-r1: [(1, 'generic'), (2, 'generic'), (3, 'generic')]
- hard-lean-r2: [(1, 'generic'), (2, 'accept_risk'), (3, 'generic')]
- hard-lean-r3: [(2, 'accept_risk'), (3, 'generic'), (4, 'product_owner_conflict'), (4, 'product_owner_conflict')]
- hard-workbench-r1: [(3, 'generic'), (5, 'accept_risk'), (5, 'accept_risk')]
- hard-workbench-r2: [(1, 'approve_spec'), (1, 'approve_spec'), (2, 'generic'), (5, 'generic')]
- hard-workbench-r3: [(1, 'accept_risk')]

Runs whose stop reason is not `finished`:
- hard-lean-r2: stage 4: time_cap
- hard-workbench-r3: stage 3: time_cap
