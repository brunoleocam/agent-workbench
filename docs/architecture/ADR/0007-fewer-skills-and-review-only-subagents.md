# ADR-0007: Fewer skills, and subagents only for review

Status: accepted
Date: 2026-12-04

## Context

0.7.0 shipped 42 skills and 10 agents. The evidence against that size:

- In every benchmark run (phases 3, 4, 7, 8, 9), 0 of 42 skills were invoked, and the only agent delegated to was `reviewer`. The lean arm (rules, verification scripts, `reviewer`, two hooks, no skills) matched or beat the full plugin on test mutation score and on keeping the spec current, at lower cost.
- In 36 local sessions of real use, 7 skills were invoked at least once (`brainstorm`, `implementation-plan`, `design`, `ui-ux`, `design-system`, `design-review`, `init-agent-system`) and `reviewer` accounted for 11 of 15 agent delegations; `planner`, `implementer`, `tester`, `debugger`, and `security-reviewer` were never called.
- The skill listing ran past the host's size budget: in a Claude Code session, 16 of the 32 model-visible skills were listed with no description, so they could not be routed to.
- A planning, implementing, testing, or debugging subagent starts without the conversation's context and has to rebuild it; the main session already holds it.

Full review: `docs/progress/skill-agent-review.md`.

## Decision

1. **Skills: 24, of which 14 are model-visible.** Pipelines keep one skill and move their stages to references (`design`, `architecture`). Skills that were one layer of the same work merge (`tdd`, `test-hygiene`, `staged-task`, `refactoring` into `implementation`; `root-cause` into `bug-fix`; `investigation` into `debug`; `change-request` into `feature`; `new-project` into `brainstorm`; `ui-ux-experiment` and `apple-design` into `ui-ux`). `code-review` merges into the `reviewer` agent. `update-docs`, `context-summary`, and `git-worktree` become user-only (`disable-model-invocation`), like the existing setup commands. Content is moved, not dropped.
2. **Agents: 4.** The main session (the orchestrator) plans, implements, tests, and debugs with the skills. Subagents remain only where independence from the author matters: `reviewer`, `security-reviewer`, `design-reviewer`. `orchestrator` stays as the main-thread role for `claude --agent` and Cursor. `planner`, `implementer`, `tester`, `debugger`, `designer`, and `frontend-implementer` are removed.
3. **Workflow graph:** the nodes those agents owned keep their ids and edges; they now have `agent: orchestrator` and a `skill` field naming the skill that does the work. `next_step.py` passes `skill` through.
4. Cursor stays supported: user-only skills and the orchestrator agent work the same there.

This supersedes the role split of ADR-0003 for planning, implementation, tests, and diagnosis. Its review roles (`reviewer` with the Verification Audit, `security-reviewer`) are unchanged.

## Alternatives

- **Keep everything and only shorten descriptions** (done in 0.7.0): did not change usage, and the listing still overflowed.
- **Cut to the lean arm (no skills):** the benchmark supports it for small HTTP APIs, but design, architecture, and debugging flows were never benchmarked and are the ones real use invoked. Merging keeps them.
- **Keep the specialist subagents for parallel work:** nothing measured shows a gain, and the main session can still start a general subagent when a task is truly parallel.

## Consequences

- About half the listing text the agent sees at session start, and every model-visible description fits.
- Old commands (`/tdd`, `/design-system`, `/architecture-review`, ...) no longer exist; `/help` lists where each went. Projects prepared with `--for-cloud` keep stale copies of removed subagents until deleted.
- The benchmark has not been rerun on 0.8.0. Whether the smaller set changes quality or cost is not measured.
