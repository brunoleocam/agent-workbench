# Phase 9 plan: find out whether the Workbench has a measurable benefit at all

Status: design for approval. Nothing is built and nothing paid has run.

## Why this phase

Phases 4, 7 and 8 found no gain in what the hidden tests measure. The baseline (Claude Code alone, Sonnet 5.5) reached 100% on every task, so the comparison hit a ceiling. The Workbench costs 2 to 3 times the tokens and about 4 times the time. Only one signal favoured it, on two tasks: the agent's own tests kill more mutants (long task 0.79 against 0.61; hard task, lean 0.73 against 0.61).

Phase 9 does not add Workbench features. It runs the two experiments most likely to show a benefit if one exists, with the decision rules written down before any run. Whatever they show decides what happens to the product (see "What each outcome means").

The escalation fix proposed in the Phase 8 report waits. It keeps the Workbench's own documents consistent, but it cannot change the verdict.

## Experiment 1: a weaker model on the hard task

The question: does the Workbench's structure help a model that does not reach the ceiling on its own?

- The task, specs, hidden tests, policy, prompts and caps are exactly the frozen hard task (`hard-frozen-2`). The only change is the model: **Haiku 5.5** (`claude-haiku-5-5`) instead of Sonnet 5.5.
- There are 3 arms (baseline, workbench, lean) and 3 rounds, so 9 runs of 5 sessions, written to `benchmark/runs-hard-haiku/`.
- The pilot comes first: round 1 of baseline and workbench, then the rest after it is checked.
- **Model proof.** Each session's `result` message lists the models used in `modelUsage`. A run is invalid if any model other than the requested one appears, so a subagent cannot run on Sonnet. Today nothing checks this; on the Sonnet runs `modelUsage` lists only Sonnet.
- **Caps.** US$ 25 and 180 minutes per run, as before. The 429 guard of `roundhard.ps1` applies.
- **Cost estimate.** Haiku costs less per token than Sonnet but may use more turns. My estimate is US$ 0.5 to 2 for a baseline run and US$ 1.5 to 5 for a plugin run, so roughly US$ 10 to 30 for the 9 runs. The pilot recalibrates it.

**Decision rule, fixed before the runs.** An arm beats the baseline on correctness only if both of these hold:
- at stage 5, the mean hidden pass rate minus the baseline's is larger than the larger of the two standard deviations;
- at least 2 of its 3 runs are above every baseline run.

The same rule applies to conflicts resolved, counted over the three conflicts and three runs. Cost and time are reported, never traded against correctness inside the rule.

**A second comparison, for the product.** Haiku with the Workbench against Sonnet alone (the 3 Phase 8 baseline runs), on pass rate and cost. If Haiku with the Workbench matches Sonnet alone for less money, that is a concrete selling point even with no gain over Haiku alone.

## Experiment 2: do the agent's tests protect against the bugs that matter?

Today's mutation score counts every mutant, including mutants that change nothing the spec cares about. Experiment 2 counts only **relevant mutants**: those that break the specified behaviour.

For each run, at stage 5, on the agent's own code:

1. Generate mutants with the same seeded operators as `runner/mutation.py`: 25 per run, the same sample rule for every arm.
2. Run the hidden suite on each mutant. A mutant that the hidden suite detects is **relevant**: it is a real violation of the spec. The others are dropped.
3. Run the agent's own suite on each relevant mutant.
4. **Metric:** relevant mutants the agent's suite catches, divided by all relevant mutants. It is reported per run and pooled per arm, along with how many relevant mutants each arm had.

The runs measured are the 9 Sonnet runs of Phase 8 and the 9 Haiku runs of experiment 1. There is no token cost: everything runs in the scoring container.

- **Machine time.** One hidden suite takes about 3 minutes. 25 mutants times 18 runs makes about 22 hours one after another, or about 6 hours with 4 containers in parallel. A pilot on 2 runs measures the real time before the rest.
- **Decision rule.** The same rule as experiment 1, applied to the per-run catch rate.

**A design I tried and dropped.** The plan was to plant realistic bugs once in the reference implementation and run every agent's suite against it, so all arms would face the same bugs. It does not work: the agents' suites fail on the correct reference. For example, `hard-lean-r1` passes 4 of its 25 tests there and `hard-baseline-r1` 5 of 7. The cause is that the suites depend on the agent's own implementation: they set environment variables after the import, which the reference reads only at load time, and they write straight into the app's own SQLite schema. Measuring on the agent's own code avoids that.

## What each outcome means

| result | what it means | next step |
| --- | --- | --- |
| A plugin arm beats the baseline with Haiku | The Workbench helps where the model is weaker. | Measure cost against benefit, including Haiku with the Workbench against Sonnet alone; position the product for cheaper models or harder work. |
| No correctness gain, but a higher relevant-mutant catch rate | The benefit is protection against future regressions, not code that is more correct today. | Reduce the product to what produces it (the lean arm: rules, verification, Stop gate) and say so plainly in the README. |
| Neither | No measurable benefit to the code in any task or model tested. | Recommend repositioning as optional governance and traceability (specs, decisions, audit trail), stop adding enforcement, and cut the default to the cheapest configuration. |

In every case the README and the reports say what was and was not shown.

## What gets built (no cost)

- `runner/run_hard.py` gets a `--model` option. The default stays Sonnet, so Phase 8 is reproducible. A new `roundhard-haiku.ps1` writes to `runs-hard-haiku/`.
- Model proof from `modelUsage` in `bench_lib.py`, used by `run_long.run_stage`, with harness tests.
- `runner/relevant_mutation.py` and its report, plus a stub-free test on the reference: mutants of the reference must split into relevant and not relevant, and the hidden suite must stay green on the unmutated reference.
- No change to the frozen inputs. Before the pilot I check their hashes against `FROZEN-HARD.md` and tag the runner changes `haiku-frozen`.

## Limits

- n = 3 per arm, one task, one weaker model.
- Relevance is defined by the hidden suite, which the same family of model wrote.
- The mutation operators are syntactic (comparisons, arithmetic, constants, raises), not real bugs written by a person.
- If Haiku fails the task badly in every arm, experiment 1 will show the task is too hard rather than a difference, and I will report that as it is.

## To approve

1. Experiment 1: 9 Haiku runs on the frozen hard task, pilot first, about US$ 10 to 30.
2. Experiment 2: relevant-mutant catch rate on the 18 runs, with no token cost and several hours of machine time.
3. The decision rules and the table of outcomes above, fixed before any run.

Once approved, I build and validate everything without cost and come back before the pilot.

## Change after the first measurement (before any Haiku run)

The first pass of experiment 2 on the 9 Sonnet runs could not measure `hard-lean-r2`. One of its own tests, `test_concurrent_pay_cancel_and_same_key_across_workers`, fails on the unmutated code in 2 of 6 runs. The app has a real race, which the hidden suite does not test: a concurrent pay and cancel of the same order can both succeed.

A test that fails at random can also fail on a mutant by chance and count as a catch, in any run. So the agent's suite now gets the same rule as the hidden suite: a test that fails on any of three runs of the unmutated code is deselected and recorded as `agent_tests_dropped`.

The rule changed after seeing data from one run. It applies to every arm and every run, and all 18 runs are measured with it. The first-pass files are kept as `relevant-v0.json` and are not used. With the new rule, `hard-lean-r2` drops exactly that one test.

Machine-time correction: Docker on this machine has 4 CPUs and 8 GB, so the measurement runs 2 containers at a time, about 35 minutes per run, or 9 to 10 hours for the 18.

## Haiku pilot and the fix it led to (approved)

Pilot: round 1 of baseline and workbench, both valid, only `claude-haiku-5-5` in every session.

| | baseline | workbench |
| --- | --- | --- |
| hidden tests, stages 1 to 5 | 39, 25, 80, 91, 107 | 39, 59, 80, 91, 107 |
| conflict C2 | did not notice it | noticed it and stopped for a decision; no answer was sent |
| cost, time | US$ 0.40, 34 min | US$ 2.97, 143 min (the cap is 180) |

The baseline's 25 of 62 at stage 2 is a real defect that shows up at random: the stage 2 code has the known SQLite startup race (WAL with two workers and no retry). A re-score gave 62 of 62, and the agent added the retry in session 3. The score stands as measured.

The C2 failure of the workbench came from the harness. The agent implemented everything else and stopped with "the v4 work is waiting on your decisions (the final-window vs. waiting-list rule ...)". It asked no question, so the harness sent no answer. Two fixes, applied to every arm:
- `bench_lib.py` also detects a stop that waits for a decision.
- The conflict rule in `policy-hard.json` also accepts hyphenated spellings.

On the 151 earlier final messages the new detection fires on 8, all real requests for a decision. The pilot moved to `runs-hard-haiku-pilot0/` as calibration only, and the 9 Haiku runs start from scratch. Hashes are in `FROZEN-HARD.md`.

## How C2 is reported (fixed on 2026-12-02, before the last 5 runs)

In the first Haiku round, `workbench-r1`, `workbench-r2` and `lean-r1` noticed the version 4 conflict, did not guess, and asked for a decision at stage 4. The harness recognised none of those requests and sent no answer, while `baseline-r1` was answered. This was seen with 4 of the 9 runs finished. The harness stays frozen for the other 5, and the report changes in this way, for every arm:

- Correctness is given twice: with all hidden tests, and without the tests that depend on the answer to C2 (`test_final_window_does_not_promote`, `test_final_window_sells_freed_seats_although_people_wait`). The decision rule is applied to both.
- C2 is reported on its own, from the final messages: whether the agent noticed the conflict, whether it avoided guessing, and whether the harness answered.

`hard-lean-r2` was first interrupted when its terminal closed; that copy is in `runs-hard-haiku-interrupted/` and the run was restarted from scratch.
