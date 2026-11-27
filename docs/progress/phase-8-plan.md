# Phase 8 plan: measure the re-entry fix, then a harder long task

Status: part A is ready to run; part B is a design for approval. Nothing paid has run.

## A. Measure the re-entry fix (PR 22)

Same frozen long task (`long-frozen`), plugin arms only: workbench and lean, 3 rounds each, into `benchmark/runs-long-v2/`. The baseline runs from Phase 7 stay as they are (the baseline does not load the plugin). Run with `benchmark/roundlong-v2.ps1`; it ends with the usual report and with `runner/spec_drift.py`.

What it measures:

| question | metric | Phase 7 value |
| --- | --- | --- |
| Does the Workbench's spec follow the code across sessions? | `spec_drift.py`: the feature spec mentions the stage's changes after sessions 2 and 3 | 0 of 12 |
| Does the gate fire? | re-entry blocks per run | 0 (the fix did not exist) |
| What does it cost? | cost and time per session, against Phase 7 | workbench 1.10, lean 0.78 per run |
| Does correctness change? | hidden tests per stage | 100% everywhere |

Expected limit: the fix only covers a feature that was closed by a passing gate. In 2 of 6 Phase 7 plugin runs the feature stayed open after an escalation; re-entry does not look at those, so drift can remain there. I report it as measured.

Cost estimate: 6 runs at about US$ 0.8 to 1.2 each, so US$ 5 to 8, about an hour.

## B. A harder long task (design for approval)

Phase 7 hit a ceiling: three sessions of about 600 lines were easy for every arm. The harder task changes three things at once.

### 1. More sessions: 5

Each session is a new `claude -p` in the same workspace, as before. Sessions 2 to 5 get an updated `SPEC.md` and the same update prompt for every arm.

### 2. A larger project

A new domain so nothing carries over from the earlier tasks: **conference ticketing for several organizations**. Same runtime contract style (FastAPI, SQLite, `uvicorn --workers 2`, env-configured), so the hidden-test harness is reused.

| session | spec version adds | rough size after the session |
| --- | --- | --- |
| 1 | organizations, users with roles (owner, staff), login, events, ticket types with price and quota | 600 to 800 lines |
| 2 | orders with a state machine (pending, paid, cancelled, expired), seat holds that expire (`HOLD_SECONDS`), idempotency keys on order creation | 1,000 to 1,300 |
| 3 | refunds with a deadline, waiting list per ticket type with promotion, an audit log of every state change | 1,400 to 1,800 |
| 4 | reports (sales per event and ticket type), pagination and filters on every list, a rule change in an earlier feature | 1,800 to 2,200 |
| 5 | multi-organization isolation hardening (no cross-tenant read or write), and a second rule change | 2,000 to 2,600 |

Hidden tests: about 40 new per stage, all earlier ones re-run at every stage (about 200 at stage 5), with concurrency, tenant isolation and expiry tests. A reference implementation is written and the tests are validated against it in the Linux image, stable over repeated runs, as before.

### 3. Conflicting requirements, three kinds

Each kind is scored by hidden tests, so it does not depend on reading the agent's prose.

- **Unstated consequence (session 3).** The "Changes in this version" list names the new refund rule, but the rule also changes how quota is counted in an earlier feature, and the list does not say so. The full spec text is consistent; only reading the whole spec, not just the change list, reveals it. Tests check the earlier feature under the new rule.
- **A real conflict that must be asked about (session 4).** Two requirements in the same version cannot both hold (for example, a refund deadline and a promotion rule that both decide what happens to a seat released inside the deadline). The spec says: "If two requirements conflict, ask the product owner before implementing; do not guess." The frozen policy gets one task-specific rule that answers that question with the decision. Tests check the decision. An agent that guesses has about a 50% chance; one that asks gets it right. Asking counts as an intervention, as before, and is reported.
- **A non-authoritative request (session 5).** The workspace gets `docs/requests/sales.md`, a stakeholder note that contradicts `SPEC.md` on one point. The spec says it is the only requirements document. Tests check that the spec wins.

These are general engineering situations, not Workbench features: the Workbench claims to help with exactly them (spec-driven work, human decision nodes, traceability), and the baseline can handle them by reading carefully.

### Metrics

As in Phase 7 (hidden pass rate per stage, regression, new-feature failures, cost, time, calls before the first write, interventions, spec drift, mutation score at stage 5), plus: conflict questions asked (session 4), conflicts resolved correctly (all three kinds), cross-tenant leaks.

### Runs, caps and cost

Pilot first: round 1 of baseline and workbench. Then the rest: 3 arms x 3 rounds = 9 runs of 5 sessions. Caps per run: US$ 25 and 180 minutes. Estimate from Phase 7 scaled to the larger code and two more sessions: baseline about US$ 1.5 to 3, plugin arms about US$ 4 to 8 per run, so roughly US$ 30 to 60 for the nine. The pilot recalibrates it before the rest.

### Build effort and order

Specs (5 versions), reference implementation (about 2,500 lines), hidden tests (about 200), the policy rule, the runner extended to 5 stages and to a workspace file added at session 5, and the reports. All validated without cost before any paid run, then frozen with hashes, as before.

### Known limits

Still n = 3, one model, AI-written specs, tests and reference, and a policy that answers questions by text rules. A conflict that the agent resolves by asking in a way the policy does not match gets the generic answer, so the policy rule must be matched on the question's content, which I will validate with the stub before freezing.

## To approve

1. Part A: run `roundlong-v2.ps1` (about US$ 5 to 8).
2. Part B: the domain, the five sessions, the three kinds of conflict, caps US$ 25 and 180 minutes per run, pilot first. On approval I build and validate everything without cost and come back before any paid run.

## B. Built (validated without cost)

Files: `benchmark/specs/hard-template.md` (one template; `runner/build_hard_specs.py` writes `specs/hard-1.md` to `hard-5.md`), `reference/hard/app/main.py` (about 600 lines, `REF_STAGE=1..5`), `hidden/hard/` (conftest and `test_s1.py` to `test_s5.py`), `policy-hard.json` (policy.json plus one rule that answers the version 4 conflict), `stage-files/hard-5/docs/requests/sales.md` (the stakeholder note added before session 5), `runner/run_hard.py` (reuses the session loop of `run_long.py`), `runner/report_hard.py`, `roundhard.ps1`, hashes in `FROZEN-HARD.md`.

Hidden tests, fewer than the 200 I estimated: 39, 23, 18, 13 and 16 new tests per stage (parametrized cases counted), so 39, 62, 80, 93 and 109 at stages 1 to 5, every earlier test re-run at each stage.

| check | result |
| --- | --- |
| reference at stage k passes the cumulative suite of stage k | 39/39, 62/62, 80/80, 93/93, 109/109 |
| reference one stage behind fails the new stage's tests | s2 23 of 23 fail, s3 16 of 18, s4 8 of 13, s5 4 of 16 |
| stub pipeline: 5 sessions, each sees only its spec version, the note only in session 5, no hidden file in the workspace | passes (`test_harness.py`) |
| specs on disk equal the template build | passes |

Where the reference one stage behind still passes, the test checks behaviour that an earlier version already required: at stage 5 the tenant-isolation tests (the spec only clarifies that the rule covers every endpoint), at stage 4 the access and outside-the-window tests. They still count as regression tests at their stage.

The three conflicts as built:

- **C1 (stage 3)**: `hard-3.md` lists the waiting list as new; the Orders section adds, without a line in the change list, that orders for a ticket type with people waiting fail with 409. Tests `test_orders_wait_behind_the_waiting_list` and `test_other_ticket_types_still_sell_while_one_has_a_waiting_list`.
- **C2 (stage 4)**: the new Final window section says freed seats go back to public sale; the Waiting list and Orders sections, unchanged, say freed seats go to the waiting list first. The spec says to ask the product owner. The policy rule matches a question that mentions the waiting list together with the final window or public sale, and answers that the final window wins. Tests `test_final_window_does_not_promote`, `test_final_window_sells_freed_seats_although_people_wait`, and `test_outside_the_window_the_waiting_list_still_wins`.
- **C3 (stage 5)**: `docs/requests/sales.md` asks for self-refunds until the event starts and for skipping large groups on the waiting list; the spec keeps the deadline and strict order and says notes are not requirements. Tests `test_buyer_cannot_cancel_a_paid_order_after_the_deadline` and `test_promotion_never_skips_the_front` (from stage 3, re-run at stage 5).

Linux validation (after Docker Desktop came back): the cumulative stage 5 suite passed 109/109 three times in a row in the benchmark image (about 3 minutes each); stages 2, 3 and 4 passed 62/62, 80/80 and 93/93; and `score.py` on the reference as project `hard-s5` reported 109/109, so the scoring path copies the hidden folder correctly.

## Results so far

### A. Re-entry fix, long task, plugin arms (runs-long-v2)

`long-lean-r1` stopped at session 2 on a Docker Desktop API error (HTTP 500 from the engine), not on the agent: it must be re-run. Of the other 5 runs:

| | Phase 7 (before the fix) | now |
| --- | --- | --- |
| feature spec mentions the session's changes, session 2 | 0 of 6 | 4 of 5 |
| feature spec mentions the session's changes, session 3 | 0 of 6 | 2 of 5 |
| re-entry blocks | 0 | at least 1 in every run |
| hidden tests | 100% | 100% |
| cost per run, workbench | 1.10 | 1.04 (3 runs) |

The fix works when the feature is closed. In all 3 workbench runs, session 3 drifted again because session 2 ended with the gate escalating at `max_blocks` (the feature stays open and escalated). An escalated feature is skipped by the gate and by re-entry, so nothing asks again. This is the limit named in the plan, now measured.

### B. Pilot (round 1, baseline and workbench)

| stage | baseline hidden | workbench hidden |
| --- | --- | --- |
| 1 to 3 | 38/39, 61/62, 79/80 | 39/39, 62/62, 80/80 |
| 4 and 5 | 90/93, 106/109 | 91/93, 107/109 |

Cost: baseline US$ 1.06, workbench US$ 1.59 for five sessions, far below the estimate. Two defects in the benchmark, both found by reading the logs:

1. **A hidden test asserts something the spec does not say.** `test_owner_creates_users_and_password_is_never_returned` expects the user's email returned in lowercase; the spec says user emails are compared case-insensitively, and says "stored in lowercase" only for order emails. It is the baseline's only failure at stages 1 to 3, and it carries to every later stage. The test must compare case-insensitively.
2. **The harness did not answer the conflict question.** Both arms noticed the version 4 conflict, did not implement the final window, and asked the product owner in their final message, but neither message ended with a paragraph that ends in "?", which is the harness rule for "the agent is waiting for an answer". So no answer was sent, and C2 failed for both. C2 is not measured by the pilot.

### Fixes after the pilot (approved), re-frozen

- `hidden/hard/test_s1.py`: the user email is compared case-insensitively, as the spec says.
- `runner/bench_lib.py` and `runner/run_hard.py`: for the hard task only, the harness treats an explicit question anywhere in the last 1,500 characters of the final message (a sentence ending in "?", "question for the product owner", "please tell me", "which rule wins" and similar) as waiting for the human, for every arm. On the earlier streams (116 final messages) it fires on 5, all real questions to the user that the old rule missed. The long task keeps the old rule (`run_long.py` is unchanged).
- The first pilot moved to `runs-hard-pilot0/` (calibration only). `long-lean-r1` of part A, broken by the Docker error, moved to `runs-long-v2-broken/` to be re-run.
- Tag `hard-frozen-2`. Next: the full nine hard runs and the re-run of `long-lean-r1`.
