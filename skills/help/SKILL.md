---
name: help
description: Explains each profile slash command, when to use it, and what it refuses to do. Use only when the user invokes /help.
disable-model-invocation: true
---

# /help

Reply only with the guide below, in the language the user is writing in. Do not start any flow.

## How to use

Call a command by name in a new conversation. In Claude Code, commands carry the plugin prefix: `/agent-workbench:feature` instead of `/feature`. A command handles one phase. The next one does not start on its own, unless the skill itself says which comes next.

Typical order for something new: `/brainstorm` → approved spec → `/implementation-plan` → `/git-worktree` if you want isolation → `/implementation` → independent review by the `reviewer` subagent → `/update-docs` → `/commit-push` only if you ask.

Defect: `/debug` → `/bug-fix` (which ends with the root-cause record).

New visual interface: `/design` (interview → three directions → you choose → `DESIGN.md`) → `/ui-ux` one screen at a time. A variant of one screen inside an existing design: `/ui-ux` compares 2 or 3 variants, you choose, then it builds that one.

Every UI file goes through `lint_design.py`, an anti-slop lint that blocks the classic generic-AI tells (default indigo, purple gradients, emoji icons, filler text, invented metrics). In Claude Code it runs on each edit and reports to the agent without blocking.

A trivial change needs no command. An old repository is not migrated wholesale.

For M or larger with `/init-agent-system`, the gates are scripts in `.agent-system/scripts/`: `validate_spec.py`, `validate_tasks.py`, `check_proofs.py` (runs the tests and records the real exit code), and `validate_verification.py` (exits 0 only with tested criteria, proofs of the current code, a review, and blocking findings resolved). `classify_floor.py --feature <slug> --declared <C>` checks the declared complexity against the diff and refuses one below its floor without a justification. In Claude Code the `Stop` hook keeps an M+ feature working until `validate_verification.py` exits 0, then asks you at the attempt or cost limit (off: `AGENT_WORKBENCH_STOP_GATE=off`). `check_mutation.py` adds an optional mutation score; `ci_gate.py` runs the gate on pull requests (`init_project.py --with-ci`). Contracts in the plugin's `agent-system/docs/cli.md`.

The flow itself is a graph in `.agent-system/workflow.json`. `validate_workflow.py` checks it (`--mermaid` draws it), `next_step.py` says which node comes next and stops on your decisions, escalating to you after 3 failed gates, `metrics.py` shows time, tokens, revisions, skills used, classifications, and stop gate blocks, and `timeline_view.py --feature <slug>` shows what each verdict was based on.

## Commands

- `/brainstorm` — a raw idea. One question at a time, alternatives, a design approved by you. Writes no code and no plan. For a brand-new project it also scaffolds PRD, architecture, spec, tasks, and progress; does not create `AGENTS.md`.
- `/feature` — a feature in an existing system: impact, spec, tasks, implementation, tests, and review. Also handles new scope in the middle of a task (change request): updates the spec or creates a dependency before continuing.
- `/implementation-plan` — an already approved design. A plan with real paths, code examples, and verification commands, for someone who does not know the repo.
- `/implementation` — one step at a time: a task of the plan, a large request split into 3 to 7 verifiable steps, or a refactor that keeps behavior. Test first (red, green, refactor) and tests that prove behavior.
- `/debug` — reproduces and finds the cause with evidence; does not guess patches. Also investigates how the system works without changing it.
- `/bug-fix` — minimal fix after the cause is confirmed, with a regression test and, for a non-trivial defect, the root-cause record.
- `/design` — the design pipeline for a new interface: interview, three directions, `DESIGN.md` with tokens, review. Skips what is approved and stops wherever you must answer or choose. Name a stage to run only it (new brief, new directions, update `DESIGN.md`).
- `/design-review` — six-axis self-critique, a 28-question checklist, and the lint, reported in plain prose. Fixes before delivering.
- `/ui-ux` — builds an interface with empty, error, loading, and success states, and verifies the flow; compares 2 or 3 variants first when you have not chosen. Follows `DESIGN.md` when it exists, runs the lint, and has a motion reference for drag, swipe, sheets, and springs.
- `/architecture` — the architecture pipeline for a new system or a structural change: interview with capacity estimate, options, `ARCHITECTURE.md` with scaling stages and ADRs, review against the contract. Name a stage to run only it (record an ADR, move to the next scaling stage, review infrastructure).
- `/security-review` — security audit of the feature or the repository by the `security-reviewer`, with stack references. Produces a report with SEC findings; does not fix without your authorization. It is not Cursor's built-in `security-review` subagent.
- `/security-best-practices` — secure coding in the detected stack, loading only its reference. Distinguishes vulnerability from hardening.
- `/lessons` — proposes, lists, confirms, or rejects project lessons. Only you confirm; only confirmed lessons enter the context. A confirmed lesson can be promoted to your global store, shared by every project, if it has no path, URL, secret, or project name.
- `/roadmap` — shows which phase and task you are in, what is left, and what is blocked. Also creates, updates, or renders the Canvas view (`/roadmap visual`). Only in a project with `/init-agent-system`.
- `/commit-push` — branch before editing; with green tests, a single approval from you for commit, push, PR, and merge. Without approval, nothing leaves your machine.

Only when you call them:

- `/init-agent-system` — installs the system in this project without deleting existing config and without creating empty docs.
- `/git-worktree` — an isolated copy of the repository. Asks for your agreement. Does not push.
- `/update-docs` — aligns the spec, a new ADR, or progress with what changed. Does not rewrite an accepted ADR.
- `/context-summary` — a summary of up to 10 lines (goal, decisions, files, next steps) to paste into a new chat. Does not reread files or write anything.
- `/create-agent` — creates a specialized subagent and registers the delegation in the orchestrator.
- `/create-skill` — creates a new skill in the plugin and adds the command to this guide. Does not create a skill inside the repository unless you ask.
- `/agent-status` — agents, skills, rules, hooks, and the workflow state.
- `/timeline` — the append-only events of the initialized project.
- `/help` — shows this guide.

## Subagents

The main session plans, implements, tests, and debugs. Subagents only review, because the author of the work should not review it:

- `reviewer` — compares requirements, spec, criteria, tests, and code, with a Verification Audit (would the test fail if the requirement were wrong?). Ask for it by name for a code review.
- `security-reviewer` — security findings when the risk is HIGH or CRITICAL, or on `/security-review`.
- `design-reviewer` — independent review of a built screen against `DESIGN.md` and the lint.
- `orchestrator` — not a subagent: run the main session as it (`claude --agent agent-workbench:orchestrator`, or Cursor).

Commands removed in 0.8.0 and where they went: `/new-project` → `/brainstorm`; `/tdd`, `/test-hygiene`, `/staged-task`, `/refactoring` → `/implementation`; `/root-cause` → `/bug-fix`; `/investigation` → `/debug`; `/change-request` → `/feature`; `/code-review` → the `reviewer` subagent; `/ui-ux-experiment`, `/apple-design` → `/ui-ux`; `/design-discovery`, `/design-directions`, `/design-system` → `/design`; `/architecture-discovery`, `/architecture-options`, `/architecture-system`, `/architecture-review` → `/architecture`.
