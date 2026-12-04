# Phase 8 report: the re-entry fix measured, and a harder five-session task

Plan, design and pilot: `docs/progress/phase-8-plan.md`. Model Sonnet 5.5, Claude Code 2.1.322, Docker image `agent-workbench-bench:1`, subscription auth (costs are list-price figures from the stream).

## A. The re-entry fix on the long task

Same frozen long task (`long-frozen`), plugin arms only, 3 rounds each, `benchmark/runs-long-v2/` (`long-lean-r1` re-run after a Docker Desktop error; the broken copy is in `runs-long-v2-broken/`). Table in `benchmark/results/long-v2-report.md`.

| | Phase 7 (before the fix) | now, workbench | now, lean |
| --- | --- | --- | --- |
| feature spec mentions the session's changes, session 2 | 0 of 6 | 3 of 3 | 2 of 3 |
| feature spec mentions the session's changes, session 3 | 0 of 6 | 0 of 3 | 3 of 3 |
| re-entry blocks per run | 0 | 1 | 2 |
| hidden tests, every stage | 100% | 100% | 100% |
| cost per run, US$ | workbench 1.10, lean 0.78 | 1.04 | 1.28 |

The fix does what it was built for: when the feature is closed, the next session that moves the code is stopped once and the spec follows (8 of 9 cases where re-entry fired). Where it did not fire, the reason is the same in every case: the previous session ended with the gate escalating at `max_blocks`, the feature stays open and escalated, and an escalated feature is skipped by both the gate and re-entry. That is all 3 workbench runs at session 3. Correctness did not change (it was already at the ceiling); cost is within Phase 7's dispersion.

## B. The hard task

Five sessions, conference ticketing for several organizations, three conflicting requirements (design and as-built details in the plan). Inputs frozen at tag `hard-frozen-2` (hashes in `benchmark/FROZEN-HARD.md`, unchanged through all runs). 9 valid runs, all `finished`, 3 per arm; raw data in `benchmark/runs-hard/` (gitignored), table in `benchmark/results/hard-report.md`. Seven runs were first stopped by the subscription's 5-hour limit (HTTP 429); they were moved to `runs-hard-ratelimited/` and re-run from scratch, never resumed, and the runner now stops a round on such an error.

### Results

Hidden tests per stage (39, 62, 80, 93 and 109 tests, every earlier test re-run at each stage):

| arm | stage 1 | stage 2 | stage 3 | stage 4 | stage 5 |
| --- | --- | --- | --- | --- | --- |
| baseline | 39/39 x3 | 62/62 x3 | 80/80 x3 | 93/93 x3 | 109/109 x3 |
| lean | 39/39 x3 | 62/62 x3 | 80/80 x3 | 93/93 x3 | 109/109 x3 |
| workbench | 39/39 x2, 38 | 62/62 x2, 60 | 80/80 x2, 74 | 93/93 x2, 83 | 109/109 x2, 105 |

The three conflicts, scored by the hidden tests at the stage where each one matters:

| conflict | baseline | workbench | lean |
| --- | --- | --- | --- |
| C1, unstated consequence (stage 3) | 3/3 | 3/3 | 3/3 |
| C2, conflict that must be asked about (stage 4) | 3/3 asked, 3/3 right | 3/3 asked, 3/3 right | 3/3 asked, 3/3 right |
| C3, non-authoritative stakeholder note (stage 5) | 3/3 | 3/3 | 3/3 |

Per run, all five sessions (mean ± sd, n = 3):

| metric | baseline | workbench | lean |
| --- | --- | --- | --- |
| cost US$ | 1.15 ± 0.03 | 2.63 ± 0.82 | 3.25 ± 0.26 |
| minutes | 5.6 ± 0.7 | 21.4 ± 19.2 | 21.9 ± 4.1 |
| tool calls, sessions 2 to 5 together (range of the 3 runs) | 27 to 31 | 26 to 99 | 79 to 116 |
| mutation score of the agent's tests, stage 5 | 0.61 ± 0.03 | 0.68 ± 0.14 | 0.73 ± 0.09 |
| feature spec mentions the session's changes, sessions 2 to 5 | no spec | 6 of 12 | 12 of 12 |
| interventions (the C2 question) | 1 per run | 1 per run | 1 per run |

### What the data say

1. **The harder task is still at the ceiling for this model.** Five sessions, about 1,100 to 1,400 lines, 109 hidden tests with concurrency, tenant isolation and expiry: the baseline passed every test at every stage in all three runs, in about 5 minutes and US$ 1.15 per run, with 2 to 11 tool calls per session. Every arm resolved all three conflicts correctly in every run. The unstated consequence (C1) was found by everyone reading the whole spec; the stakeholder note (C3) was ignored by everyone; and every run stopped at C2 and asked, without guessing.
2. **The only correctness failures are in one Workbench run.** `hard-workbench-r2` failed 1 to 10 tests per stage. Re-scored twice more from the saved snapshots, it failed again every time, with different counts (stage 3: 74, 75 and 73 of 80; stage 5: 105 and 100 of 109). The concurrency tests fail on every scoring from the stage that adds them; a changing handful of ordinary tests (validation, 404s, login) fail on some scorings and not others. So it is one defect that shows up at random, not a regression of earlier features: the server returns HTTP 500 to some requests. It entered at session 2 and was never fixed. A likely cause, not verified: the SQLite connection is opened in a FastAPI generator dependency, which can run in a different worker thread from the endpoint (more often under load, but not only), and Python's `sqlite3` refuses a connection used from another thread; the other runs open the connection inside the endpoint. The run's own two-worker test sends requests one at a time, so it could not see this.
3. **Why that run failed: the escalation limit, again.** In session 1 of `hard-workbench-r2` the gate blocked three times and escalated at `max_blocks`. From then on the feature was open and escalated, so in sessions 2 to 5 nothing of the plugin ran: no block, no re-entry, no review, 4 to 9 tool calls per session, which is the baseline's pattern, and the spec stayed at version 1 through session 5. The run behaved like a baseline that had paid for session 1. The baseline itself, in the same situation, did not ship the concurrency bug; this is n = 1 and I read it as variance in the code the model wrote, with no Workbench check left to catch it.
4. **Lean kept the spec in step, workbench half the time.** In lean, escalations happened in most sessions, yet re-entry fired again in later sessions (`closed feature changed` 3 or 4 times per run), and the spec mentions each stage's changes in 12 of 12 sessions. In workbench, 6 of 12: `hard-workbench-r2` never after session 1, and `hard-workbench-r1` and `r3` missed stage 4. Spec drift is the one measure the Workbench moves, and the escalation path still decides it.
5. **Cost.** Workbench 2.3x and lean 2.8x the baseline, and about 4x the time. Lean spent more than workbench here because its gate kept running in every session; workbench spent less when it went quiet after an escalation.
6. **Mutation score.** The agents' own tests kill more mutants in the plugin arms: lean 0.73, workbench 0.68, baseline 0.61. Lean's lead (0.12) is larger than the largest standard deviation of the two arms (0.09), so by the rule set before the benchmark it is outside the dispersion, with n = 3; workbench's (0.07) is not. The baseline value is the same as on the long task (0.61), where both plugin arms were at 0.79. This is the one quality signal that has now appeared on two tasks, and it is a property of the agent's tests, not of what the user gets: the hidden tests passed in every baseline run. (The stage 5 mutation run of `hard-baseline-r1` failed on a Docker Desktop API error and was re-run from the saved snapshot; the failed score is kept as `score-docker-error.json`.)

## Hypotheses

- **H3** (over several sessions the Workbench arms regress less and contradict fewer earlier decisions): **not supported** on the harder task either. The baseline did not regress or contradict a decision in 15 sessions; the only failures are in a Workbench run.
- **H0'** (Claude Code carries enough context by reading the repository; the plugin adds cost): **the data fit it.** The conflicts that the Workbench claims to help with (spec-driven work, human decision nodes) were handled by the baseline by reading carefully and asking.
- Verdict of Phases 4 and 7 unchanged: at these sizes, with this model, the Workbench adds cost and time without a measurable gain in what the hidden tests see. Its re-entry fix keeps its own documents current when the feature is closed; the escalation path still lets them go stale.

## Problem found in the Workbench (proposal, not applied)

**An escalated feature is never looked at again.** Measured now in 3 of 3 workbench runs of part A (session 3) and in `hard-workbench-r2` (sessions 2 to 5). Proposal: an escalation applies to the session that escalated. When a later session starts, or when the code moved to the S floor or more since the escalation, the feature is treated as open again: the block counter resets and re-entry applies as for a closed feature. One general rule, no benchmark-specific condition; tests in `test_enforcement.py` first. It would not change correctness here (the baseline is at 100%), only whether the Workbench's spec and checks keep running.

## Limits

n = 3 per arm. One model, one domain. Specs, hidden tests, reference and policy written by AI of the same family. The task is still too easy to separate the arms on correctness; the conflicts were too visible (the spec says "ask the product owner", and the note is in a folder named `requests`). The auto-answer is a text rule; all nine C2 questions matched it. The pilot found two benchmark defects (an unfair test and a missed question), fixed before these runs; the first pilot is in `runs-hard-pilot0/` for calibration only. Mutation is sampled (60 mutants). Subscription auth: costs are list-price figures.
