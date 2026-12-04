# Changelog

Versions before 0.7.0 are summarized under "New in" in the README.

## Unreleased

### Changed (ideas adapted from pstack, cursor/plugins, MIT)

- `reviewer`: a blocker or major finding about behavior must be proven by a run (failing test, repro, or command output) with the command in its evidence; an unproven one is at most minor. Rule `05` says the same.
- Rule `00` and the `CLAUDE.md` template: a brief to an explore or general-purpose subagent is self-contained (goal, scope, read-only, out of scope, no questions to the user, short answer format), because that subagent does not see the conversation.
- `benchmark/README.md`: a blinding checklist for new rounds (preregistration, no experiment names in what the agent sees, repeated cells, negative control, ablation, adherence from the transcript, A/B order swap). It lists two gaps still open: the container user is named `bench`, and the blind review runs a single pass.

## 0.8.0 (2026-12-04)

### Changed (fewer skills and agents, ADR-0007)

- 42 skills became 24: 14 the agent can pick, 10 that run only when the user calls them. In 0.7.0, 16 of the 32 model-visible skills were listed with no description because the listing overflowed; now every description fits. Review and evidence: `docs/progress/skill-agent-review.md`.
- Pipeline stages became references of their pipeline: `design-discovery`, `design-directions`, `design-system` are `skills/design/references/stage-*.md`; `architecture-discovery`, `-options`, `-system`, `-review` are `skills/architecture/references/stage-*.md`. Run `/design` or `/architecture` and name the stage.
- Merged: `tdd`, `test-hygiene`, `staged-task`, `refactoring` → `implementation`; `root-cause` → `bug-fix` (the record step); `investigation` → `debug`; `change-request` → `feature`; `new-project` → `brainstorm` (`references/new-project.md`); `ui-ux-experiment` → `ui-ux` (comparing variants) and `apple-design` → `ui-ux/references/apple-design/` (license kept); `code-review` → the `reviewer` agent.
- `update-docs`, `context-summary`, and `git-worktree` are user-only (`disable-model-invocation`).
- 10 agents became 4. The main session plans, implements, tests, and debugs with the skills; `reviewer`, `security-reviewer`, and `design-reviewer` do the independent reviews; `orchestrator` stays for `claude --agent` and Cursor. `planner`, `implementer`, `tester`, `debugger`, `designer`, and `frontend-implementer` were removed; their instructions moved to `feature/references/planning.md`, `implementation` (and `references/proofs.md`), `debug`, `design`, and `ui-ux`.
- `workflow.json`: the nodes of the removed agents keep their ids and edges, with `agent: orchestrator` and a new `skill` field. `next_step.py` returns `skill`, and `validate_workflow.py --mermaid` shows it.
- Rules `00`, `01`, `02`, `economia-de-tokens`, the `CLAUDE.md` template, `contracts.md`, `/help`, and both READMEs follow the new set. `/help` ends with where each removed command went.

### Changed

- Rule 03 asks for a test with two or more processes on the same store for code that keeps shared state, including startup initialization. Found in the benchmark's medium round (a start race in 2 of 9 runs).

### Added (spec first)

- `PreToolUse` check (`spec_first.py`): before the first production code file of a project with no spec and no recorded classification, the write is denied once or twice with the reason (classify small work, or write the spec first). It allows the write after a classification or any spec exists, never denies more than twice, and `AGENT_WORKBENCH_SPEC_FIRST=off` turns it off. Found in the benchmark: the spec followed the code in 6 of 6 plugin runs.

### Fixed

- The Stop gate reopens a closed feature: when the code moved at least to the S floor after the feature's gate passed and its spec did not, it asks once per workspace state to update the spec, tasks and proofs (or start a new feature) and reclassify. `SessionStart` puts the same warning in the session context. The snapshot at close is a git tree written through a temporary index (`reentry.py`); the user's index and history do not change. Found in the benchmark's long task: the Workbench's own spec still described version 1 after three sessions in 6 of 6 plugin runs.
- The spec-first check now also reads `Bash` commands that write production code (`>`, `>>`, `tee`, `sed -i`). The first version only saw `Edit`, `Write` and `MultiEdit`, and the benchmark's agents create files with shell redirects, so it never fired in round 2.

- The Stop gate no longer escalates `no_progress` while the agent is writing the spec, tasks, review, or proofs after a block. Its progress check now includes those documents, which the workspace fingerprint leaves out on purpose. Found in the benchmark's simple round (3 of 3 runs).
- The Stop gate no longer escalates `no_progress` while a subagent (for example the reviewer) has started and not yet stopped. Its work is progress that has not landed. `max_blocks` still caps the loop. Found in the benchmark's medium round.

### Added

- `validate_verification.py` warns `spec-after-code` when the Stop gate had to ask for the classification before the feature was classified (the spec followed the code). It is a warning for the reviewer and fails only with `--strict`.

## 0.7.0 (2026-11-19)

### Added

- `classify_floor.py`: a deterministic floor for the declared complexity, measured from the git diff (files, lines, attack surfaces). A declaration below the floor exits 1 unless a justification is recorded as `CLASSIFICATION_DOWNGRADED`.
- Claude Code `Stop` hook goal loop: an M+ feature cannot end the session while `validate_verification.py` fails. It escalates to the user after `max_revisions` blocks, at a per-feature cost budget, or with no progress. Escapes: `AGENT_WORKBENCH_STOP_GATE=off` and `STOP_GATE_WAIVED`.
- `ci_gate.py` and `init_project.py --with-ci`: a pull request check that runs the proofs and the gate for changed M+ features.
- `check_mutation.py`: an optional mutation proof for Python files listed in `Mutate:`. With `mutation_min_score`, the gate requires a fresh score.
- `SKILL_USED` events (the Skill tool and typed plugin slash commands, names only). `metrics.py` now reports skills, classifications, and stop gate activity.
- Evals: `downgrade-refused`, `stop-gate-loop`, `mutation-catches-weak-test`, `mutation-strong-tests`. `run_evals.py` supports git fixtures and hook steps.
- ADR-0004 (declared test runner, proposed), ADR-0005 (work queue and issue to PR, design only), ADR-0006 (isolation for untrusted code, design only).
- `docs/progress/skill-inventory.md`.

### Changed

- In Claude Code the main session is the only orchestrator. The `orchestrator` agent is no longer "use proactively" and no longer delegates when it runs as a subagent.
- The `CLAUDE.md` block gains the classification floor, the Stop gate, mutation, and a condensed context-economy section.
- `feature-development` merged into `feature`; `lean-investigation` merged into `debug` (section "Reading little"). There are now 42 skills.
- Fourteen skill descriptions shortened, from about 12,400 to about 9,100 characters of listing text.

### Fixed

- `layout.json` `proof_allow` was dropped by `resolve_layout` and never reached `check_proofs.py`.

### Removed

- The Cursor-only rules `mcp-triagem-obrigatoria` and `uso-ferramentas-mcp`. Projects initialized before keep a copy in `.cursor/rules/` until it is deleted by hand.

### Upgrade

Run `/init-agent-system` again in each project to copy the new scripts. Add `--with-ci` for the pull request workflow.
