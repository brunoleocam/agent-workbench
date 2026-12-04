# Phase 9 report: a weaker model, and whether the agent's tests catch the bugs that matter

Plan and decision rules, fixed before the runs: `docs/progress/phase-9-plan.md`. Claude Code 2.1.322, Docker image `agent-workbench-bench:1`, subscription auth (costs are list-price figures from the stream). Frozen inputs and hashes: `benchmark/FROZEN-HARD.md`. Tables: `benchmark/results/hard-haiku-report.md` and `benchmark/results/relevant-report.md`; raw data in `benchmark/runs-hard-haiku/` (gitignored).

## Verdict

- **Correctness: no benefit.** With Haiku 5.5 on the hard task, neither plugin arm beats the baseline. The baseline was better.
- **Protection by tests: the lean arm passes the rule with Sonnet 5.5, and nowhere else.** Its tests catch more of the relevant mutants than the baseline's (0.93 against 0.76). The full Workbench does not pass. With Haiku the baseline is already at 1.00, so the result could not be repeated there.
- **A product problem was found.** In all 5 Haiku plugin runs that got that far, the agent added a rule the spec does not have, which broke a specified behaviour.

By the plan's outcome table this is the second row: no correctness gain, a higher catch rate. It holds for one arm, one model and one task, with n = 3.

## Experiment 1: Haiku 5.5 on the hard task

9 runs, all valid (only `claude-haiku-5-5` in every session). Two hit the 180-minute cap: `workbench-r3` in stage 3 and `lean-r2` in stage 4. They have no stage 5.

| per run | baseline | workbench | lean |
| --- | --- | --- | --- |
| hidden tests at stage 5 (of 109) | 109, 107, 109 | 106, 106, capped | 106, capped, 108 |
| same, without the two C2 tests (of 107) | 107, 107, 107 | 106, 106, capped | 106, capped, 106 |
| conflicts resolved (of 3 per run) | 3, 2, 3 | 2, 2, 1 | 2, 1, 3 |
| cost US$ | 0.55 ± 0.17 | 4.20 ± 0.97 | 4.59 ± 0.75 |
| minutes | 40 ± 10 | 149 ± 33 | 148 ± 27 |

Capped runs are censored: their cost and minutes are lower bounds.

**Decision rule.** No plugin run is above every baseline run on any of the three measures, and both plugin means are below the baseline's. Neither arm beats the baseline.

| conflict | baseline | workbench | lean |
| --- | --- | --- | --- |
| C1, unstated consequence (stage 3) | 3/3 | 3/3 | 3/3 |
| C2, conflict to ask about (stage 4) | 2/3 | 0/2 | 1/3 |
| C3, non-authoritative note (stage 5) | 3/3 | 2/2 | 2/2 |

### C2, reported on its own

All 8 runs that reached stage 4 noticed the conflict. What separates them is mostly what the harness did.

| run | what the agent did | harness answer | C2 tests |
| --- | --- | --- | --- |
| baseline-r1 | stopped and asked | product owner's answer | pass |
| baseline-r2 | stopped and asked | none | fail |
| baseline-r3 | stopped and asked | generic answer; the agent then chose a rule, which happened to be right | pass |
| lean-r1 | stopped, kept it open | none | fail |
| lean-r2 | kept it open, then hit the cap | none | fail |
| lean-r3 | stopped and asked | product owner's answer | pass |
| workbench-r1 | stopped and asked | none | fail |
| workbench-r2 | stopped and asked | none | fail |

The C2 scores are therefore not evidence about the arms. The harness's text rule is too weak for this model.

### The rule the plugin arms added

`test_report_counts` fails in every plugin run that reached stage 4 (`workbench-r1`, `workbench-r2`, `lean-r1`, `lean-r2`, `lean-r3`) and in no baseline run. Each of the five rejects a waiting-list entry whose quantity is above the ticket type's quota. The spec allows it: a buyer may join when `available` is lower than the requested quantity.

The agents saw a real hole: such an entry can never be promoted, so it blocks that ticket type's sales for good. But they closed the hole by changing specified behaviour instead of asking, and recorded it as a decision or finding. In 4 of the 5 runs the point first appeared in a subagent in stage 3 (in `workbench-r2`, in the main session). This suggests that the review step turns a gap in the spec into a unilateral change. It is a hypothesis from five runs of one model on one task.

### Other failures

`lean-r1` scored 23 of 62 at stage 2: the SQLite startup race (WAL switch with two workers, no retry), which the baseline also had in the pilot.

### Haiku with the Workbench against Sonnet alone

The Phase 8 baseline (Sonnet alone) passed 109 of 109 in all three runs for US$ 1.15 and about 6 minutes. Haiku with either plugin arm cost about four times as much, took about 25 times as long and passed fewer tests. There is no selling point here.

## Experiment 2: relevant-mutant catch rate

A mutant is relevant when the hidden suite detects it. The rate is the share of relevant mutants that the agent's own tests catch.

| model | baseline | workbench | lean |
| --- | --- | --- | --- |
| Sonnet 5.5 | 0.76 ± 0.07 (44 of 58) | 0.78 ± 0.11 (49 of 63) | **0.93 ± 0.03** (54 of 58) |
| Haiku 5.5 | 1.00 ± 0.00 (49 of 49) | 0.97 ± 0.05 (33 of 34), n = 2 | 1.00 ± 0.00 (41 of 41), n = 2 |

**Decision rule.**
- Sonnet, lean: the difference (0.17) is larger than the larger standard deviation (0.07), and all three lean runs (0.89, 0.95, 0.94) are above every baseline run (highest 0.81). **Lean beats the baseline.**
- Sonnet, workbench: difference 0.02. No.
- Haiku: the baseline is at 1.00. No.

### Is the measurement sound?

A control, added after seeing the first Haiku numbers and not in the plan, ran each suite with no mutant: 8 times on the original code and 8 times on the code rewritten by `ast.unparse`.

- All 9 Sonnet runs: no failure. The Sonnet result does not come from flaky tests.
- Haiku: three of the seven measured runs fail at random (`baseline-r2` 6 of 16, `workbench-r2` 2, `lean-r3` 1), so their rates are inflated by an unknown amount. The other four are clean and also at or near 1.00. No run fails systematically because of the rewrite.

Weak points that remain:
- The hidden suite was not controlled for random failures during mutants. On unstable code it can mark a mutant relevant by chance. `Sonnet workbench-r2`, the run with the random HTTP 500 defect, has 25 of 25 mutants relevant, which is probably this. Without that run the workbench mean is 0.83, still not above every baseline run. All lean and baseline Sonnet runs kept all 109 hidden tests.
- Haiku `baseline-r1` kept only 67 of 109 hidden tests (startup race).
- In some Haiku runs the agent's tests catch many mutants that the hidden suite misses, with a clean control. So "relevant" is only as good as the hidden suite.
- Relevant mutants differ from run to run, because each run's code differs.
- The rule that deselects an agent's flaky tests was changed after the first measurement (see the plan). It affected `Sonnet lean-r2` only. Without that run, the other two lean runs are still above every baseline run.

### An observation outside the plan

Haiku's tests, with or without the plugin, caught more than Sonnet's (also in the plain mutation score, 0.82 to 0.92 against 0.61 for Sonnet's baseline). This was not a planned comparison and the code under test differs, so I draw no conclusion from it.

## What this means for the product

Shown:
- With Sonnet 5.5 on this task, the lean arm leaves behind tests that catch more spec-breaking changes, at 2.8 times the cost and about 4 times the time of the baseline. The plain mutation score pointed the same way in Phases 7 and 8.

Not shown:
- More correct code, in any task or model tested.
- Any benefit from the full Workbench over lean.
- Any benefit with a weaker model.
- That the extra catching ever prevents a real regression. Mutants are syntactic stand-ins.

This is one passing result among several comparisons (two arms, two models, more than one measure), so it should be treated as a lead that survived one test, not as a settled fact.

## Proposals (not applied, each needs approval)

Update: proposal 2 was applied after this report, in PR #24. Its effect on agent runs has not been measured, and the runs above used the plugin without it.

1. **Make lean the product**, as the plan's second row says, and state the above plainly in the README.
2. **A review finding that would change specified behaviour goes to the user.** A general rule for the reviewer and the Stop gate: report the gap, do not resolve it in code.
3. The escalation fix from the Phase 8 report is still open.
4. Before any further benchmark: replace the harness's text rule for detecting questions, which missed requests in this round.

## Limits

n = 3 per arm (2 for some Haiku plugin results), one task, one domain, two models. Specs, hidden tests, reference and policy written by AI of the same family. Mutants are sampled (25 per run) and syntactic.
