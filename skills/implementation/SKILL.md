---
name: implementation
description: Implements code one verified step at a time - a specified task, a large request split into steps, or a refactor - with test first (red, green, refactor) and tests that prove behavior. Use to implement a task, work in parts, refactor, or write tests (implementar, TDD, etapas, refatorar, teste).
---

# Implementation

One step at a time. Do not implement large slices or parts unrelated to the step's requirement. Pick the section that matches the work:

- a task from a spec: **Specified task**;
- a large request without a spec of its own (several files or parts, or the user asks to do it in parts): **Staged request**;
- a restructure without new behavior: **Refactoring**.

All three use the **Test-first cycle** and the **Test hygiene** rules below.

## Specified task

0. If the plan stamped a `Baseline` for the task, run `check_drift.py --feature <slug> --task <TASK-ID> --strict` first; on exit 1, stop and report instead of editing.
1. Point to the exact requirement or acceptance criterion. If none exists for non-trivial behavior, go back to `feature` (or `brainstorm` for something new) and write the spec first.
2. Point to the tests or evals that prove that requirement.
3. Read the spec, the ADRs, and the existing code. Do not change requirements, architecture, or unrelated code; honor the task's `Out of scope:` list. On a sensitive surface (rule `08`), apply `security-best-practices` with only the reference for this stack.
4. Make the smallest change that satisfies the task, with the test-first cycle. Use the ladder from rule `00` (needed at all? already in the codebase? standard library or platform? installed dependency? one expression? then new code). Before editing, list every caller, test, fixture, config, and export the change touches. A shortcut with a known limit gets one comment: `shortcut: <the limit>, <when to upgrade>`.
5. Run the target verification and the relevant regression. For a feature with TEST definitions, record proofs with `check_proofs.py` as described in [references/proofs.md](references/proofs.md).
6. Report the files changed, the commands run, and the results, including failures; do not claim success without that evidence. End with one or two lines on what was skipped or left unchecked.
7. Update the task status and the project artifacts. When the project is opted in, record IMPLEMENTATION_STARTED and IMPLEMENTATION_COMPLETED, or TEST_FAILED, through `record_event.py`.

Do not declare the step complete with a required test failing.

If a new idea, bug, requirement, or dependency appears, stop and follow the change-request section of `feature`.

When closing the step, write the checkpoint (rule `06-checkpoint-and-progress`): what went in, spec met, tests and results, review, findings, fixes, what remains, blockers, next step. The next step comes from the task graph.

Significant change: after this step is green and the regression passes, hand it to the `reviewer` agent before calling the work done.

## Staged request

If the work follows the spec-driven flow (M or larger in rule `01-request-classification`), the steps are the spec's tasks; use **Specified task**. This section does not create a PRD, ADR, or detailed plan (that is `/implementation-plan`).

1. Plan: 3 to 7 steps, one line each, in the format `N. <deliverable> — verification: <test, command, or check>`. Each step can be verified alone and leaves the system working.
2. Order: dependencies first; the highest-risk step as early as possible.
3. Show the plan. Ask for confirmation only if there is a decision for the user (scope, approach); otherwise start with step 1.
4. In each step: edit only what is needed and run its verification with filtered output.
5. Verification failed: fix it within the step. Do not advance with a red step. If you must change the plan, adjust it and say so in one line.
6. Step closed: one line `Step N ok: <evidence>`. Do not repeat the whole plan.
7. Stop and ask the user when the step requires their decision or a validation you cannot do (visual, external environment, credential).
8. At the end: a short list of the steps with status. If the conversation got long, offer `/context-summary`.

## Refactoring

The intended behavior does not change. If behavior must change, stop and use `feature`.

1. Name what improves (boundaries, duplication, complexity) and what must stay the same.
2. Make sure tests characterize the current behavior. If none exist, write them before moving code and watch them pass on the old code.
3. A new architecture decision becomes an ADR. Do not decide relevant structure only in the diff.
4. Take the smallest coherent step. Run the characterization tests and the regression after each step.
5. Do not mix a feature, bugfix, or mass formatting in the same step.
6. Review with the `reviewer` agent, looking at unnecessary changes and unintended behavior.
7. Update the checkpoint if the work is relevant: what changed in the structure, which tests proved the behavior stayed the same.

## Test-first cycle

No production code without a failing test first, failing for the right reason.

1. Red. Write the smallest test that expresses the acceptance criterion. Run it. Confirm it fails for the expected reason, not because of a setup error.
2. Green. Write the minimum to pass. Run the target test.
3. Refactor. Improve the code without changing behavior. The relevant suite stays green.

If production code was written before the test, delete that code and start over from the test. Do not adapt the test to fit the code already done.

Bug: the red test is the reproduction. The fix comes after.

Skip the cycle only for a throwaway prototype the user asked for, or when no runner exists; then say what was not verified. Doubts of "just this once" on code that will stay: do the cycle.

## Test hygiene

A test is evidence of behavior, not a description of the internal implementation. When writing or reviewing a test:

- The name states the behavior and the condition.
- A test fails for one reason. If it needs several unrelated asserts, split it.
- Arrange, act, assert are visible. No magic data scattered around.
- Deterministic: no `sleep` to synchronize, no uncontrolled clock or randomness, no real network in a unit test.
- It does not depend on suite order.
- It does not assert a private detail (how many times an internal function was called) if the contract is the observable result.
- The test that covers a bug fails on the old code for the bug's reason.
- Explicit fixtures and mocks. Mock only at the boundary you do not control.

If a test passes with the wrong implementation, it is useless. Rewrite the test before trusting it.
