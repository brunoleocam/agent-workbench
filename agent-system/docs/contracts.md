# Handoff contracts

Every handoff between the orchestrator (the main session) and a reviewer subagent uses a `handoff` block in simple YAML (key: value and lists). No free-form report. What is already in a file is cited by path, not copied.

Input (the orchestrator sends):

```yaml
handoff: in
agent: reviewer
feature: reset-password        # slug shared by spec, tasks, reviews, and security
task: TASK-001
requirements: [REQ-001]
acceptance: [AC-001]
verification: [TEST-001]
risk: {complexity: M, security: LOW}
artifacts: [docs/specs/reset-password.md, docs/tasks/reset-password.md]
evidence: [.agent-system/proofs/reset-password.json]
changed_files: [src/reset.py, tests/test_reset.py]
```

Output (the agent returns):

```yaml
handoff: out
agent: reviewer
status: completed              # completed | blocked | failed | needs_decision
task: TASK-001
artifacts: [docs/reviews/reset-password.md]
findings: [FIND-001]           # IDs (FIND-NNN, SEC-NNN) or "none"
blockers: []
next_step: implement           # fix the finding, then proofs and review again
```

Fields without a value stay as an empty list. `needs_decision` names the decision in `blockers`.

## Per agent

### orchestrator
Input: the user's request, `state.json`, `layout.json`. Output to the user: class, complexity, risk, next node, and gate. Planning, implementation, tests, and diagnosis are done by the orchestrator itself with the skills (`feature`, `implementation`, `debug`, `design`, `ui-ux`), so they have no handoff. It does not receive a handoff from another orchestrator.

### reviewer
Input: `feature`, `artifacts`, `evidence`, diff. Output: `status` PASS, PASS_WITH_WARNINGS, or FAIL; the path of `<reviews_dir>/<slug>.md`; `findings` with FIND-NNN; the Verification Audit result.

### security-reviewer
Input: scope (feature or repository), `changed_files`, `risk`, triggers. Output: the report path, `status`, `findings` with SEC-NNN and a count by severity. It does not fix.

Refutation mode: input adds `mode: refute` and one `claim` (location, attacker-controlled input, sensitive point, impact), without the finder's reasoning. Output: `verdict` (`confirmed`, `refuted`, or `unresolved`) with `path:line` evidence, or the exact missing fact for `unresolved`. No report is written. Run it in a fresh context so the finder never confirms its own finding.

### design-reviewer
Input: `feature`, `task`, `changed_files`, and the page name. Output: `status` PASS, PASS_WITH_WARNINGS, or FAIL (FAIL with any open lint P0); the path of `<reviews_dir>/<slug>-design.md` (with `fingerprint`); `findings` with FIND-NNN. It does not fix. The design report is a separate artifact that `validate_verification.py` does not read; the orchestrator blocks the screen while it is FAIL, and the `reviewer`'s `<slug>.md` stays the gate.
