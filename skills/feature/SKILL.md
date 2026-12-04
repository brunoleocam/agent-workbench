---
name: feature
description: Specifies and implements a feature or behavior change in an existing system - impact, spec, tasks, tests, implementation, review - and handles scope changes found mid-task. Use for a feature, enhancement, new behavior, or a change of scope (feature, funcionalidade, mudança de escopo).
---

# Feature

Precondition: the request is a FEATURE, complexity S or larger. XS does not use this skill.

## Procedure

1. Inspect the existing code and docs. Do not rebuild documentation that will not be changed.
2. Plan it (details in [references/planning.md](references/planning.md)): impact, spec delta, ADR only if the architecture changes, tasks. Do not create the whole tree in an old repo.
   - problem and outcome
   - functional and non-functional requirements where they fit
   - constraints, assumptions, and existing behavior affected
   - acceptance criteria
   - spec of what the system must do
   For M or larger, in the traceable format (`agent-system/docs/artifacts.md`): REQ in EARS, AC, TASK, and TEST. Gate: `validate_spec.py --feature <slug> --require-approval`, the user's approval, then `validate_tasks.py --feature <slug>`.
3. Implement each task with `implementation`, test first. Sensitive surface: `security-best-practices` skill.
4. Run `check_proofs.py --feature <slug>` to record the proofs ([../implementation/references/proofs.md](../implementation/references/proofs.md)).
5. HIGH or CRITICAL risk: `security-reviewer` writes `<security_dir>/<slug>.md`.
6. Review goes to the `reviewer`, with a Verification Audit, in `<reviews_dir>/<slug>.md`. FAIL goes back to fix, test, and a new review.
7. `validate_verification.py --feature <slug>` exits 0. Without that, it is not done.
8. Write the checkpoint. The next step comes from the tasks and dependencies. New scope in the middle goes through **Change request** below.

For S: a short spec and the test that proves the change, with no IDs and no mandatory gates.

## Artifacts

Spec of the changed behavior, tests that prove acceptance, checkpoint. PRD only if the feature is big enough. ADR only if there is an architecture decision.

## Done

Acceptance met, relevant tests green, review PASS or findings documented, state updated. For M or larger, `validate_verification.py` exiting 0.

## Change request

Something new appeared while `TASK-X` was in progress. Do not change `TASK-X`'s code to absorb it without classifying it.

### Classify

- Local implementation adjustment
- Requirement change
- Spec change
- Architecture change
- Prerequisite dependency
- New independent task
- Bug in existing behavior

### Impact

List what is affected: requirements, specs, ADRs, tests/evals, tasks, dependencies, possible regressions.

### What to do

| Class | Action |
| --- | --- |
| Small local adjustment | Update the current task's code and tests |
| Requirement, spec, or architecture | Write `docs/changes/CR-NNNN.md` and update the artifacts before continuing |
| Dependency or new task | Create the task and record that `TASK-X` depends on `TASK-Z`. Do not resolve the dependency inside unrelated work |
| Existing bug | Record it and use `bug-fix` if it is blocking; otherwise leave it as a separate task |

`docs/changes/CR-NNNN.md`: what appeared, class, impact, decision, artifacts updated, task that can resume.

Resume `TASK-X` only after that update. The next step comes from the dependencies, not from the impulse to keep editing.

The reviewer does not fix on its own.
