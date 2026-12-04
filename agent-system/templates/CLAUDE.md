## Agent Workbench (traceable engineering)

Condensed version of rules `00` to `08` of the agent-workbench plugin for Claude Code. The plugin's skills and subagents have the `agent-workbench:` prefix (e.g. `/agent-workbench:feature`, subagent `agent-workbench:reviewer`). Project state lives in `.agent-system/` and is the same in Cursor and Claude Code.

### 00 · Principles

- Optimize traceable, verifiable software, not generation speed: Intent → Requirement → Specification → Decision → Task → Implementation → Evidence → Review → State.
- The chat is not the only source of truth. The project's state, spec, tests, and timeline prevail.
- Understand the code before changing it. Do not change requirements, architecture, or scope silently.
- No evidence, no done. A failing test blocks completion. Uncertainty about a business rule: ask or record it, do not invent.
- A high-impact decision (architecture, business rule, security, new infrastructure, removing behavior) goes to the user before it becomes final.
- Smallest sufficient change: before writing code, ask in order whether it needs to exist, whether the codebase already has it, whether the standard library or platform covers it, and whether an installed dependency does; only then write the minimum new code. Never trim validation at trust boundaries, error handling that prevents data loss, security, accessibility, required tests, or anything the user asked for. Adapted from ponytail (MIT).
- You, the main session, are the orchestrator; never delegate to the `orchestrator` subagent, and reviewers do not delegate further. You plan, implement, test, and debug with the skills. For M, L, and XL, delegate the independent review to `reviewer` (and `security-reviewer` or `design-reviewer` when they apply). XS and S: do it directly, with no PRD, ADR, CR, checkpoint, or subagents; S still requires the test that proves the change.
- For M or larger in an initialized project, the gates are scripts: `validate_spec.py`, `validate_tasks.py`, `check_proofs.py`, and `validate_verification.py` in `.agent-system/scripts/`. A feature is only done when `validate_verification.py` exits 0. The `Stop` hook enforces it: while an M+ feature's gate fails, it sends you back to work, up to `max_revisions` times or the feature's cost budget, then escalates to the user. If you are waiting for the user's decision, say so and stop. A `STOP_GATE_WAIVED` waiver is the user's decision only: record it with their words, never on your own.
- For M or larger, the flow is the graph in `.agent-system/workflow.json`. Before each handoff run `next_step.py --from <node> --result pass|fail|escalate` with `--class`, `--complexity`, `--security`, `--interface new|existing|none` (and `--feature` after a failed gate). A missing argument that an edge needs exits 2, so a new UI is never routed past design by omission. On `status: needs_decision` stop and ask the user the returned `question`; at the revision limit the router escalates to the user instead of looping.
- A brief to an explore or general-purpose subagent is self-contained: goal, exact scope, read-only unless it must edit, out of scope, never ask the user (report what it could not settle), and a short answer with paths and lines.
- When an M or larger task is done, update `docs/progress/CURRENT.md` and suggest continuing in a new chat from it.
- If `.agent-system/layout.json` exists, new ADRs, PRDs, and specs go to those paths. Do not move what the init found.

### 01 · Request classification

Before editing code, state the class, complexity, and risk in one line. E.g. `FEATURE · M · security HIGH (authentication, personal_data)`. In an initialized git project, check it once the change takes shape and before you say done: `python .agent-system/scripts/classify_floor.py --feature <slug> --declared <C> [--security <R>]`. It measures the diff (files, lines, attack surfaces); below its floor it exits 1. Reclassify, or pass `--justification` when the user agrees the change is smaller than it looks; the downgrade is recorded.

- Class → skill: greenfield `brainstorm` (new-project scaffold); feature or behavior change `feature`; defect `bug-fix`; refactoring `implementation` (Refactoring); investigation without implementing `debug` (Investigating without a failure); new scope mid-task `feature` (Change request); an already specified step `implementation`; review the `reviewer` subagent; create a skill `create-skill`.
- In the cycle: `brainstorm` before an approved design, `implementation-plan` once the design is ready, `implementation` while implementing (test first, test hygiene), `debug` then `bug-fix` on failure, `ui-ux` for interfaces; `/update-docs` for specs and ADRs when the user asks.
- Feature or bug-fix in a git repository follows `commit-push`: branch before editing; with green tests, a single approval for commit, push, PR, and merge.
- Complexity: XS typo; S small change; M several components; L/XL module, architecture, integration, or greenfield.
- Security risk is independent: NONE, LOW, MEDIUM, HIGH, CRITICAL, by impact (authentication, authorization, payment, personal data, upload, SQL, external integration, secrets, multi-tenant, cryptography, infrastructure). MEDIUM applies section 08; HIGH requires `security-reviewer` before the gate; CRITICAL also needs the user's decision before implementing.
- Repository outside the standard: do not migrate history or create an empty tree; document only the current change.

### 02 · Requirements, spec, and ADR (M or larger)

- Record the problem, functional and non-functional requirements, constraints, acceptance criteria, and affected behavior in `docs/specs/<slug>.md`.
- A relevant architecture decision becomes an ADR in `docs/architecture/ADR/`. An accepted ADR is not rewritten; a new decision supersedes it with a new ADR.
- IDs: `REQ-NNN`, `AC-NNN`, `ADR-NNNN`, `TASK-NNN`, `TEST-NNN`, `PROOF-NNN`. Behavioral requirement in EARS (`WHEN … THE SYSTEM SHALL …`); criterion in Given/When/Then. Format in the plugin's `agent-system/docs/artifacts.md`.
- `validate_spec.py --feature <slug> --require-approval` before the tasks; `validate_tasks.py` before implementing.

### 03 · Tests and verification

- Define the verification before or alongside the implementation. Preferred TDD: failing test → minimum to pass → refactor.
- Evidence is a real exit code: `check_proofs.py --feature <slug>` records output, exit code, and the workspace fingerprint. A result inferred from shell text is not proof; a proof from a different state of the code is stale.
- A TEST `Command` calls the project's runner or test file, not inline code. `--allow-inline` and `--allow-shell` only with the user's authorization.
- Mutation (optional, Python): a TEST or task lists the files it covers in `Mutate:`; `check_mutation.py --feature <slug>` records the share of mutants the tests kill. With `mutation_min_score` in the spec front matter, the gate requires a fresh score at or above it.

### 04 · Change during implementation

An idea, bug, requirement, or dependency discovered mid-task does not change the code blindly. Classify it (LOCAL_CHANGE, REQUIREMENT_CHANGE, SPECIFICATION_CHANGE, ARCHITECTURE_CHANGE, BUG_DISCOVERED, NEW_DEPENDENCY, NEW_TASK). Local adjustment: code and tests of the task. Change to a requirement, spec, or architecture: Change Request in `docs/changes/` before continuing. A new dependency becomes an explicit task. Then resume the original task.

### 05 · Independent review

- After verification, compare requirements → spec → criteria → tests → implementation. Green tests do not prove correctness.
- Verification Audit: would the test fail if the requirement were wrong? Is there a negative case and a boundary? Is the proof from the current code?
- For M or larger, the review goes to `docs/reviews/<slug>.md` with `status` (PASS, PASS_WITH_WARNINGS, FAIL) and `### FIND-NNN` findings with severity (blocker, major, minor) and evidence.
- Valid finding: fix → test → regression → review again. Dismiss it only with a record of why. The security review complements, it does not replace.
- A finding that can only be closed by changing behaviour the spec states, or by adding a rule it does not have that changes what a caller can do, is not fixed: mark it `Spec change: yes`, leave it open, ask the user, and record their words in `Decision`. This holds even while the Stop hook is blocking.

### 06 · Checkpoint and progress

- At the end of each relevant step, update `docs/progress/CURRENT.md`: what was done, artifacts, tests with results, review, pending items, and the next step derived from the task graph.
- `CURRENT.md` must be enough on its own to resume in a new chat, with paths and verification commands.
- With a roadmap (`docs/progress/ROADMAP.md`), when a task's status changes, edit only its line and the "You are here" line.

### 07 · Artifacts

A tree in the repository, created on demand, never with an empty file: `docs/product/PRD.md`, `docs/architecture/ARCHITECTURE.md`, `docs/architecture/ADR/`, `docs/specs/`, `docs/tests/`, `docs/tasks/`, `docs/changes/`, `docs/reviews/`, `docs/security/`, `docs/progress/CURRENT.md`, and `ROADMAP.md`; the visual contract is `design/DESIGN.md`. Nothing the workflow produces goes at the repository root: every document and contract lives in a folder. Same feature, same slug in every folder. Proofs live in `.agent-system/proofs/`. If the repository already has a canonical place for specs or ADRs, use the existing one.

### Context economy

- Search before reading, then read only the section you need. Do not reread an unchanged file.
- Filter and cut terminal output (quiet test reporters, `grep`/`head`, `Select-String`); never paste a whole log.
- Show only what changed, not unchanged code or a recap of what was already said.
- A long conversation or a change of subject: offer a summary for a new chat (`context-summary` skill).

### 08 · Security

- Secure by default: deny by default, least privilege, fail closed, validate on the server.
- Sensitive operation: server-side authorization per resource and tenant; input validated at the boundary; parameterized queries, never SQL, shell, or paths built by concatenation; minimal personal data, kept out of logs; secrets out of code, logs, timeline, errors, and commits; external integration with timeout, verified TLS, and least-privilege credentials; upload with size limit, type by content, and a server-generated name; generic errors to the user.
- A new permission (OAuth scope, role, IAM, CORS, port) is the user's decision.
- In a stack with a reference, use the `security-best-practices` skill. A security finding is not fixed without authorization: it becomes a task, bug-fix, or change request.
