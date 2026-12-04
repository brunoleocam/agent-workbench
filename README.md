<div align="right">
  <img src="https://img.shields.io/badge/version-0.7.0-green?style=flat-square" alt="Version 0.7.0" />
  <a href="README.pt-BR.md">
    <img src="https://img.shields.io/badge/README-PT--BR-blue?style=flat-square" alt="Português 🇧🇷" />
  </a>
</div>

# Agent Workbench

**A pragmatic AI engineering harness for Cursor and Claude Code.**

Agent Workbench transforms AI coding agents into a more structured, traceable, and verifiable software engineering workflow.

Instead of optimizing for code generation speed, it focuses on what actually matters: understanding requirements, making deliberate decisions, implementing the right solution, validating behavior, and producing evidence that the software works.

## Why Agent Workbench?

AI coding agents can generate code quickly, but speed alone does not guarantee good software.

Common problems include:
- Implementing ambiguous requirements.
- Making architectural decisions without documenting trade-offs.
- Writing tests that do not meaningfully verify behavior.
- Repeating reviews and unnecessary refinements.
- Losing project context between sessions.
- Treating successful code generation as proof of completion.

Agent Workbench addresses these problems through a lightweight engineering workflow built around traceability, verification, and risk-aware decisions.

Does it work better than the agent alone? See [what the benchmark showed](#what-the-benchmark-showed).

## Engineering philosophy

The guiding principle is **Minimum Effective Engineering (MEE)**:

Use the minimum process, complexity, agents, and tokens necessary to deliver software with an appropriate level of quality and safety.

This means:
- Process should scale with complexity and risk.
- Security risk is evaluated independently from implementation complexity.
- Requirements and acceptance criteria should be clear before implementation.
- Tests must provide meaningful evidence.
- Reviews should focus on material issues, not endless refinement.
- Work stops when acceptance criteria are met and relevant risks are controlled.

The goal is not more process. It is less rework and more reliable outcomes.

## How it works

```text
       User Intent
            |
            v
   Requirements & Specification
            |
            v
    Architecture Decisions
            |
            v
       Task Planning
            |
            v
       Implementation
            |
            v
     Tests & Evidence
            |
            v
     Code & Security Review
            |
            v
       Verification Gate
            |
            v
       Project State
```

The workflow adapts to the task's complexity and security risk. Small changes do not require the full process.

For medium and larger tasks, deterministic validators verify specifications, tasks, test results, and completion evidence. Agent reviews provide the complementary semantic evaluation.

## What's included?

| Component | Purpose |
|---|---|
| Rules | Persistent engineering principles, security boundaries, and token economy |
| Skills | Reusable workflows for features, planning, implementation, debugging, reviews, and more |
| Agents | Specialized roles for planning, implementation, testing, reviewing, and debugging |
| Hooks | Session context, project state, and development timeline |
| Scripts | Deterministic validation, test execution, evidence collection, and evaluation |
| References | On-demand secure coding guidance for supported technology stacks |

### Verification and evidence

The harness includes four main validation tools:

- `validate_spec.py` — validates specification structure and traceability.
- `validate_tasks.py` — validates tasks, dependencies, and verification definitions.
- `check_proofs.py` — executes tests and records actual exit codes, output, and workspace fingerprints.
- `validate_verification.py` — evaluates whether the required evidence, reviews, and task conditions are satisfied.

Proofs are tied to the workspace state, helping detect when code changes after tests have been executed.

Since 0.7.0 the gate is enforced, not only advised:

- `classify_floor.py` measures the git diff (files, lines, attack surfaces) and refuses a declared complexity below the floor unless a justification is recorded, so calling an M change S no longer turns the gates off silently.
- In Claude Code, the `Stop` hook keeps an M+ feature working until `validate_verification.py` exits 0. It stops blocking and asks you after `max_revisions` attempts, at the feature's cost budget (US$ 25 by default, `layout.json` `overrides.stop_gate`), or when the session stops again without changing anything. Escapes: `AGENT_WORKBENCH_STOP_GATE=off`, or a recorded `STOP_GATE_WAIVED` with your reason.
- `ci_gate.py` runs the proofs and the gate for every M+ feature changed in a pull request; `init_project.py --with-ci` installs a GitHub Actions workflow for it.
- `check_mutation.py` (optional, Python files) breaks the code a TEST lists in `Mutate:` one change at a time and records the share of mutants the tests kill; with `mutation_min_score` in the spec, the gate requires it. A TEST with no assertion no longer passes.

### Workflow graph

The workflow is also declared as data, in `agent-system/workflow.json`: agent, script, and human-decision nodes, conditional edges by class, complexity, risk, and interface, a parallel review group that joins at the gate, and a revision limit. Three scripts work on it:

- `validate_workflow.py` — validates the graph's structure and prints it as a Mermaid diagram.
- `next_step.py` — a deterministic router: given the current node and result, it says which node comes next. On a human node it stops with the question to ask you, and after `max_revisions` failed gates (3 by default) it escalates to you instead of looping.
- `metrics.py` — runs, time, response size, and tokens per agent, plus gates and revisions per feature, read from the timeline. Tokens come from Claude Code subagent transcripts (numbers only); Cursor sends none; since 0.7.0 also skills used, classifications with downgrades, and stop gate blocks and escalations.

Each validator verdict also leaves a decision trace (graph node, artifact paths read, workspace fingerprint), shown by `timeline_view.py --feature <slug>`.

### Security

Security is treated as an independent dimension of engineering risk.

The project includes:
- Secure engineering rules.
- Stack-specific secure coding references.
- A dedicated security review skill and agent.
- Secret redaction in relevant logs and outputs.
- Command execution guardrails.

**Important:** command guardrails are best-effort protections, not a sandbox or a security boundary against malicious code. Test files execute their contents and must be reviewed before execution.

## Quick Start

### Requirements

- Cursor or Claude Code
- Python 3, available as `python` on the PATH (the hooks call `python`)
- Git

### Installation

#### Cursor

Windows (PowerShell):

```powershell
git clone https://github.com/brunoleocam/agent-workbench "$env:USERPROFILE\.cursor\plugins\local\agent-workbench"
```

Linux:

```bash
git clone https://github.com/brunoleocam/agent-workbench ~/.cursor/plugins/local/agent-workbench
```

Reload the Cursor window using `Developer: Reload Window`.

Then open **Customize** and verify that the plugin's rules, skills, and subagents are available.

#### Claude Code

The repository is also a Claude Code marketplace. In your terminal:

```bash
claude plugin marketplace add brunoleocam/agent-workbench
claude plugin install agent-workbench@agent-workbench
```

Inside a Claude Code session, the same steps are:

```text
/plugin marketplace add brunoleocam/agent-workbench
/plugin install agent-workbench@agent-workbench
```

Start a new session (or run `/reload-plugins`). Check what loaded with:

```bash
claude plugin details agent-workbench
```

In Claude Code, every command has the plugin prefix: `/agent-workbench:feature` instead of `/feature`, and the subagents appear as `agent-workbench:planner`, `agent-workbench:implementer`, and so on.

To work on the plugin itself, load your clone for one session without installing it:

```bash
claude --plugin-dir /path/to/agent-workbench
```

### Initialize a project

In the root directory of your project, run:

```text
/init-agent-system
```

In Claude Code, run `/agent-workbench:init-agent-system`.

This initializes project-specific state, timeline, and roadmap without replacing existing project documentation or unrelated hooks.

In Claude Code, plugins have no always-on rules, so the init also writes a condensed version of rules `00` to `08` into the project `CLAUDE.md`, inside a managed block between the `<!-- agent-workbench:begin -->` and `<!-- agent-workbench:end -->` markers. It creates `CLAUDE.md` when missing and appends the block when the file exists. Text outside the markers is never changed. Commit `CLAUDE.md` with the project so the rules are versioned with it.

Cloud Agents do not load local plugins. Use `/init-agent-system` with `--for-cloud` when preparing a project for that environment.

### Updating

#### Cursor

Check the installed version in `.cursor-plugin/plugin.json` (`version` field) and compare it with the badge at the top of this page on GitHub.

1. Pull the new version into the plugin folder.

   Windows (PowerShell):

   ```powershell
   git -C "$env:USERPROFILE\.cursor\plugins\local\agent-workbench" pull --ff-only
   ```

   Linux:

   ```bash
   git -C ~/.cursor/plugins/local/agent-workbench pull --ff-only
   ```

   If the pull refuses because of local changes, run `git status` in the plugin folder and stash or discard them before pulling again.

2. Reload the Cursor window using `Developer: Reload Window`. Rules, skills, subagents, and hooks are loaded from the plugin, so they are updated right away.

3. In each project you initialized, run `/init-agent-system` again. It refreshes the managed scripts in `.agent-system/scripts/` and adds new state keys, while keeping the existing state, timeline, roadmap, documentation, and hooks. A project initialized before the state moved out of `.cursor/` has its `.cursor/agent-system/` and `.cursor/timeline/` moved to `.agent-system/` on that run.

For projects prepared with `--for-cloud`, existing rule and subagent copies are never overwritten. To refresh them, delete the copies that came from the plugin (rules `00` to `08` and the subagents) and run `/init-agent-system` with `--for-cloud` again.

#### Claude Code

1. Refresh the marketplace and update the plugin:

   ```bash
   claude plugin marketplace update agent-workbench
   claude plugin update agent-workbench@agent-workbench
   ```

2. Restart Claude Code. The update applies to new sessions.

3. In each initialized project, run `/agent-workbench:init-agent-system` again. It refreshes the managed scripts and replaces only the content of the managed block in `CLAUDE.md`: edits inside the block are lost, edits outside it are kept.

#### Differences in Claude Code

- Rules: only rules `00` to `08` reach Claude Code, through `CLAUDE.md`. `economia-de-tokens` is Cursor-only.
- Hooks: Claude Code runs `hooks/claude-hooks.json`, which feeds the same timeline as the Cursor hooks.
- State: projects keep their state in `.agent-system/` and `.agent-system/timeline/` in both editors, so a project initialized in one editor continues in the other.
- `--for-cloud` and `/roadmap visual` (Canvas) are Cursor-only.

New in 0.7.0: the gate is enforced (classification floor, the Claude Code `Stop` goal loop, the pull request check, the optional mutation proof; see Verification and evidence). In Claude Code the main session is the only orchestrator. `feature-development` merged into `/feature` and `lean-investigation` into `/debug`; the Cursor-only MCP rules were removed. Run `/init-agent-system` again in each project to get the new scripts.

New in 0.6.1: nothing the workflow produces goes at the repository root. The architecture contract is `docs/architecture/ARCHITECTURE.md` and the design contract is `design/DESIGN.md`. A contract an older version left at the root is still read (`validate_architecture.py` warns) until you move it.

New in 0.6.0: the project state moved from `.cursor/agent-system/` and `.cursor/timeline/` to a tool-neutral `.agent-system/`, so Claude Code no longer creates a `.cursor` folder; running `/init-agent-system` again moves an existing install and rewrites the Cursor hook commands. The architecture pipeline arrived in two phases: the `architecture`, `architecture-discovery`, `architecture-options`, `architecture-system`, and `architecture-review` skills, the infrastructure lint (`lint_infra.py`, for Dockerfiles, Compose, and Kubernetes), and the `ARCHITECTURE.md` contract validator (`validate_architecture.py`). Its dedicated agents come in a later version.

New in 0.5.0: the workflow is a declared graph (`workflow.json`) with a router (`next_step.py`) that stops on your decisions and escalates after 3 failed gates; validator verdicts leave a decision trace (`timeline_view.py --feature`); `metrics.py` reports time, tokens, and revisions per agent and feature; lessons can be promoted to a global store shared by your projects; and the UI/UX design pipeline (`/design`, three design agents, and the anti-slop lint) and the plan drift check (`check_drift.py`) arrived. Run `/init-agent-system` again in each project to get the new scripts, `workflow.json`, and the `revisions` state key.

Since 0.4.0, the `implementer`, `tester`, and `debugger` subagents use `model: inherit` in both editors (before, they used a Cursor-only model). To pin a model in Cursor, change `model:` in the agent file.

Commands renamed in 0.3.0 (and merged in 0.7.0): `investigacao-enxuta` (later lean-investigation) is now part of `/debug`, `resumo-de-contexto` is now `/context-summary`, and `tarefa-em-etapas` is now `/staged-task`.

## Using Agent Workbench

### How commands work

- Type `/` in the chat and pick a command (in Claude Code, commands start with `/agent-workbench:`). You can add context after it, for example `/feature add CSV export to the sales report`.
- Each command handles one phase. The next phase does not start on its own unless the command says which one comes next.
- You do not need a command for trivial changes. Just ask; the agent classifies the request (class, complexity from XS to XL, and security risk) and scales the process to it.
- Rules and subagents apply automatically. You do not call subagents directly: on medium and larger tasks, the main agent delegates to `planner`, `implementer`, `tester`, `reviewer`, `security-reviewer`, and `debugger`, and for new interfaces to `designer`, `frontend-implementer`, and `design-reviewer`.
- For larger work, start a new chat for each phase. In initialized projects, the current state lives in `docs/progress/CURRENT.md` and `docs/progress/ROADMAP.md`, so a new chat picks up where the previous one stopped.

### Recommended workflows

New feature, from idea to merge:

```text
/brainstorm
/implementation-plan
/git-worktree
/tdd
/test-hygiene
/code-review
/update-docs
/commit-push
```

Feature in an existing system, in a single guided flow:

```text
/feature
```

New repository:

```text
/new-project
```

Bug:

```text
/debug
/root-cause
/bug-fix
```

Hard or intermittent bug:

```text
/debug
/root-cause
/tdd
```

New user interface (no `DESIGN.md` yet):

```text
/design
/ui-ux
/apple-design
```

`/design` runs `/design-discovery`, `/design-directions`, `/design-system`, and `/design-review` in order and stops wherever you must answer or choose. Each can also run on its own.

Variant of one screen inside an existing design:

```text
/ui-ux-experiment
/ui-ux
```

Large request without a formal spec:

```text
/staged-task
```

Long conversation, before switching to a new chat:

```text
/context-summary
```

### Command reference

Setup and project state:

- `/init-agent-system` — installs project state, timeline, and roadmap in the current project without replacing existing configuration or creating empty documents. Run it at the project root. Add `--for-cloud` to also copy rules and subagents for Cloud Agents.
- `/agent-status` — shows agents, skills, rules, hooks, and the current workflow state.
- `/roadmap` — shows the current phase and task, what is left, and what is blocked. It also creates or updates the roadmap, and `/roadmap visual` renders it as a Canvas. Requires `/init-agent-system`.
- `/timeline` — shows the append-only event history of an initialized project.
- `/lessons` — proposes, lists, confirms, or rejects project lessons. Only you confirm a lesson, and only confirmed lessons enter the agent context. You can also promote a confirmed lesson to a global store shared by all your projects (`~/.agent-workbench/`); it is refused if it mentions a path, URL, secret, or the project's name, and a project can turn global lessons off with `"global_lessons": false` in `layout.json`.
- `/help` — shows the command guide inside Cursor.

Planning:

- `/brainstorm` — for an idea that is still raw. Asks one question at a time, proposes alternatives, and ends with a design you approve. Writes no code and no plan.
- `/new-project` — new repository: PRD, architecture, specification, tasks, and progress. Does not create `AGENTS.md`.
- `/feature` — feature in an existing system: impact analysis, specification, tasks, implementation, tests, and review.
- `/investigation` — understands how part of the system works. Does not implement.
- `/implementation-plan` — for an approved design. Produces a plan with real paths, code examples, and verification commands, written for someone who does not know the repository.
- `/change-request` — new scope discovered mid-task. Updates the specification or creates a dependency before continuing.

Implementation:

- `/implementation` — executes one step of the plan, tied to a requirement.
- `/tdd` — writes a test that fails for the right reason, then the minimum code, then refactors. No production code before the failing test.
- `/staged-task` — splits a large request into 3 to 7 verifiable steps and executes one at a time. Does not create a PRD, ADR, or detailed plan.
- `/refactoring` — changes structure while behavior stays the same, covered by tests.
- `/git-worktree` — creates an isolated copy of the repository to work in. Asks for your agreement and never pushes.

Bugs:

- `/debug` — reproduces the failure and finds the cause with evidence. Does not guess patches.
- `/root-cause` — records symptom, mechanism, evidence, and the missing test. Only after the cause is confirmed.
- `/bug-fix` — minimal fix after the cause is confirmed, with a regression test.

User interface:

- `/design` — full design pipeline for a new interface: interview, three rendered directions, `DESIGN.md` with tokens, and review. Skips approved stages and stops wherever you must answer or choose.
- `/design-discovery` — short interview, at most 5 questions with recommended answers, producing `design/brief.md`.
- `/design-directions` — three structurally different directions as HTML previews in `design/directions/`; you choose one and tune it with variety, motion, and density dials.
- `/design-system` — turns the chosen direction into `DESIGN.md` and `design/tokens.css`, with contrast pairs checked.
- `/design-review` — six-axis self-critique, P0/P1/P2 checklist, microcopy rules, and the anti-slop lint, reported in prose.
- `/ui-ux-experiment` — builds 2 or 3 interface options to compare. Does not implement all of them.
- `/ui-ux` — builds the chosen interface with empty, error, loading, and success states, and verifies the flow. Follows `DESIGN.md` when it exists and runs the lint before delivering.
- `/apple-design` — Apple-style interactive motion on the web: drag, swipe, sheets, springs, momentum, interruption, and reduced motion. Also reviews existing interactions. Does not handle layout or screen states.

Quality and security:

- `/test-hygiene` — checks that tests prove behavior, are deterministic, and fail for the right reason.
- `/code-review` — compares requirements, specification, acceptance criteria, tests, and code, including a Verification Audit (would the test fail if the requirement were wrong?). Each finding has a severity and evidence.
- `/security-review` — security audit of a feature or of the whole repository by the `security-reviewer` subagent, using the stack references. Produces a report with SEC findings and does not fix anything without your authorization. It is not Cursor's built-in `security-review` subagent.
- `/security-best-practices` — secure coding guidance for the detected stack, loading only its reference. Distinguishes vulnerabilities from hardening.

Documentation and delivery:

- `/update-docs` — aligns the specification, a new ADR, or progress with what changed. Does not rewrite accepted ADRs.
- `/commit-push` — branch before editing; with green tests, a single approval from you for commit, push, PR, and merge. Without approval, nothing leaves your machine.
- `/context-summary` — summary of up to 10 lines (goal, decisions, files, next steps) to paste into a new chat. Does not reread files or write anything.

Extending the harness:

- `/create-skill` — creates a new skill in your profile and adds it to `/help`. Does not create the skill inside the open repository unless you ask.
- `/create-agent` — creates a specialized subagent and registers when the orchestrator should delegate to it.

The anti-slop lint, `agent-system/scripts/lint_design.py`, blocks (P0) default indigo, purple-blue gradients, emoji icons, rounded cards with a side stripe, filler text, invented metrics, and placeholder image services, and warns (P1/P2) on raw colors and fonts outside the tokens, `transition: all`, removed focus outlines, and motion without reduced-motion. A color declared in the tokens or in the color section of `DESIGN.md` is the brand and passes; colors listed as forbidden in section 9 are not. In Claude Code, the hook runs it on every edited UI file and reports to the agent without blocking.

## What the benchmark showed

We ran the same tasks with Claude Code alone and with the plugin, and scored them with hidden tests the agent never saw. Four tasks (small HTTP APIs, from one session to five), three runs per arm, Claude Sonnet 5.5; the five-session task was repeated with Claude Haiku 5.5. **So far the benchmark does not show that Agent Workbench produces more correct code.**

| Question | Result |
|---|---|
| More correct code? | **No.** With Sonnet, Claude Code alone passed every hidden test on all four tasks; the plugin did better on none. With Haiku, it passed more tests than the plugin did. |
| Cost and time | Higher with the plugin: roughly 2 to 4 times with Sonnet; with Haiku about 8 times the cost and 4 times the time. |
| Do the agent's own tests catch more bugs? | **Sometimes.** Share of injected bugs caught by the agent's tests: higher with the plugin on the three-session task (0.79 against 0.61), not different on the simple and medium ones. On the five-session task with Sonnet, counting only bugs the hidden tests also detect, the reduced configuration (below) caught 93% against 76% for Claude Code alone; the full plugin (78%) did not differ. With Haiku, Claude Code alone was already at 100%. |
| Does the spec stay up to date across sessions? | Only partly. On the five-session task, the feature spec followed the changes in 12 of 12 later sessions with the reduced configuration and 6 of 12 with the full plugin. |

The *reduced configuration* is a benchmark arm with the core rules, the verification scripts, the reviewer agent and two hooks, without skills. It is not an install option.

Problems the benchmark found:

- With Haiku, in all five plugin runs that got that far, the agent added a rule the spec did not have, which broke a specified behaviour. A review finding that would change specified behaviour now goes to the user. This fix has **not** been measured with agents.
- A feature whose gate escalated to the user is not checked again in later sessions, so its spec can go stale. Not fixed.

Limits: three runs per arm, one kind of project, two models, specs and hidden tests written by AI, plugin versions that changed between rounds. Not tested: teams, human review, existing large codebases, Cursor, and the design, architecture and debugging flows. Details: [benchmark](benchmark/README.md) and the [phase reports](docs/progress/).

## Human approval and automation

Agent Workbench automates repetitive engineering work, but does not delegate every decision to an agent.

Human approval remains important for:
- Specification and architectural decisions.
- Business behavior changes.
- Security-sensitive changes and permissions.
- New infrastructure and destructive operations.
- Acceptance of residual risks.
- Committing and pushing changes when explicitly authorized.

Agents can propose decisions and changes, but important decisions remain under human control.

## Documentation

| Document | Description |
|---|---|
| [Agent System](agent-system/README.md) | Architecture, workflows, agents, and validation |
| [Artifact Format](agent-system/docs/artifacts.md) | Specification, task, and evidence formats |
| [CLI Reference](agent-system/docs/cli.md) | Script commands and options |
| [Agent Contracts](agent-system/docs/contracts.md) | Agent responsibilities and handoffs |
| [Architecture Decisions](docs/architecture/ADR/) | Architectural decisions and trade-offs |
| [Security Documentation](docs/security/) | Security reviews and accepted limitations |
| [Project Progress](docs/progress/) | Current implementation state and roadmap |

## Tests and evaluations

Run the automated test suite:

```bash
python agent-system/scripts/test_system.py
```

Run deterministic evaluations:

```bash
python agent-system/scripts/run_evals.py
```

The evaluations verify harness behavior using controlled project fixtures. They do not automatically evaluate the quality of the underlying AI model's decisions or generated code.

The current implementation has been tested on Windows and Linux (WSL2). macOS has not yet been tested. CI (`.github/workflows/ci.yml`) runs the test suite and the evals on Ubuntu and Windows, with Python 3.10 and 3.13.

## License

MIT.

Security reference materials are original project documentation based on official sources, including OWASP and framework documentation. See individual references for their sources.
