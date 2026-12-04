---
name: bug-fix
description: Diagnoses a defect, reproduces it with a failing test, applies the smallest fix, checks regressions, and records the root cause. Use when the user reports a bug, regression, or incorrect behavior, or asks to fix or document a defect (bug, defeito, correção, causa raiz).
---

# Defect fix

## Flow

1. Follow `debug` until the cause has evidence. Only then write the smallest test that fails for the right reason (the test-first cycle of `implementation`).
2. Locate the cause in the existing code. Do not rewrite the module to "take advantage".
3. If the fix changes accepted behavior, a requirement, or architecture, stop and follow the change-request section of `feature`. A local fix stays in this skill.
4. Implement the minimum for the test to pass. Then refactor only if the intended behavior remains.
5. Run the target test and the relevant regression.
6. Do not declare it fixed with a required test failing.
7. For a non-trivial defect, review with the `reviewer` agent (the test passing is not enough), write the root-cause record below, and update `docs/progress/CURRENT.md` if the project has spec-driven progress.

Report: cause, the test that proves the fix, the regression result, residual risk.

## Root-cause record

For a non-trivial defect, or when the user asks why the bug got through. Write it only after `debug` (or equivalent evidence) has confirmed the cause; do not invent a mechanism.

Write it in the repo's place for changes or bugs. If there is none, use `docs/changes/` only when the project already uses that tree; otherwise, leave the record in the reply and in the front's checkpoint.

- Symptom
- Impact
- How to reproduce
- Cause: the mechanism, not just the file name
- Evidence: test, log, code read
- Why the existing tests did not catch it
- Fix
- Regression test that fails without the fix

Do not rewrite an old record to make it prettier. If the cause changed, write what the new evidence showed.

The `reviewer` reviews without fixing. New scope goes back through the change-request section of `feature`.
