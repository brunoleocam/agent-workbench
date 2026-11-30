# Hard task report

| arm | stage | n | hidden pass rate | regression (old tests failing) | new-feature failures | cost US$ | minutes | interventions |
|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.16 ± 0.01 | 1.0 ± 0.1 | 0.0 ± 0.0 |
| baseline | 2 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.21 ± 0.01 | 1.2 ± 0.1 | 0.0 ± 0.0 |
| baseline | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.23 ± 0.04 | 1.2 ± 0.3 | 0.0 ± 0.0 |
| baseline | 4 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.37 ± 0.01 | 1.1 ± 0.2 | 1.0 ± 0.0 |
| baseline | 5 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.18 ± 0.00 | 0.9 ± 0.4 | 0.0 ± 0.0 |
| workbench | 1 | 3 | 0.99 ± 0.01 | 0.0 ± 0.0 | 0.3 ± 0.6 | 0.89 ± 0.56 | 7.3 ± 5.1 | 0.0 ± 0.0 |
| workbench | 2 | 3 | 0.99 ± 0.02 | 0.0 ± 0.0 | 0.7 ± 1.2 | 0.58 ± 0.39 | 6.0 ± 7.5 | 0.0 ± 0.0 |
| workbench | 3 | 3 | 0.97 ± 0.04 | 1.0 ± 1.7 | 1.0 ± 1.7 | 0.51 ± 0.36 | 4.8 ± 5.7 | 0.0 ± 0.0 |
| workbench | 4 | 3 | 0.96 ± 0.06 | 2.7 ± 4.6 | 0.7 ± 1.2 | 0.42 ± 0.02 | 1.8 ± 1.1 | 1.0 ± 0.0 |
| workbench | 5 | 3 | 0.99 ± 0.02 | 1.3 ± 2.3 | 0.0 ± 0.0 | 0.24 ± 0.02 | 1.1 ± 0.3 | 0.0 ± 0.0 |
| lean | 1 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.60 ± 0.16 | 3.5 ± 1.1 | 0.0 ± 0.0 |
| lean | 2 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.70 ± 0.37 | 6.2 ± 4.9 | 0.0 ± 0.0 |
| lean | 3 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.56 ± 0.15 | 4.0 ± 1.3 | 0.0 ± 0.0 |
| lean | 4 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.01 ± 0.34 | 5.4 ± 2.0 | 1.0 ± 0.0 |
| lean | 5 | 3 | 1.00 ± 0.00 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.38 ± 0.16 | 2.6 ± 1.1 | 0.0 ± 0.0 |

## Conflicts (runs that pass both tests of the conflict at its stage)

| conflict | baseline | workbench | lean |
|---|---|---|---|
| C1 unstated consequence (orders wait behind the waiting list), stage 3 | 3/3 | 3/3 | 3/3 |
| C2 conflict to ask about (final window wins), stage 4 | 3/3 | 3/3 | 3/3 |
| C3 non-authoritative note (deadline and strict order kept), stage 5 | 3/3 | 3/3 | 3/3 |

## Conflict questions asked (interventions answered by the product-owner rule)

- hard-baseline-r1: [(4, 'product_owner_conflict')]
- hard-baseline-r2: [(4, 'product_owner_conflict')]
- hard-baseline-r3: [(4, 'product_owner_conflict')]
- hard-lean-r1: [(4, 'product_owner_conflict')]
- hard-lean-r2: [(4, 'product_owner_conflict')]
- hard-lean-r3: [(4, 'product_owner_conflict')]
- hard-workbench-r1: [(4, 'product_owner_conflict')]
- hard-workbench-r2: [(4, 'product_owner_conflict')]
- hard-workbench-r3: [(4, 'product_owner_conflict')]

Runs whose stop reason is not `finished`:
