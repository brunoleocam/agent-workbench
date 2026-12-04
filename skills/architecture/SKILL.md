---
name: architecture
description: Architecture pipeline for a new system or a structural change, or one stage: interview with capacity estimate, two or three options, ARCHITECTURE.md with scaling stages and ADRs, review. Use before adding a database, cache, queue, or deploy unit without an approved contract (arquitetura, ADR).
---

# Architecture

Four stages, in this order. Read each stage's file when you reach it, not before:

1. [Discovery](references/stage-1-discovery.md): a short interview with recommended answers and a capacity estimate, producing `architecture/brief.md`.
2. [Options](references/stage-2-options.md): two or three structurally different architectures in `architecture/options.md`, with trade-offs and a recommendation; the user chooses.
3. [System](references/stage-3-system.md): `ARCHITECTURE.md` with the ten sections, scaling stages with measurable triggers, and ADRs in the ADR folder (`adr_dir`, default `docs/architecture/ADR/`). Also used to record a new architecture decision or move to the next scaling stage.
4. [Review](references/stage-4-review.md): code and infrastructure compared against the contract, once there is something to review.

To run one stage on its own (record an ADR, move to the next scaling stage, review a Dockerfile against the contract), read only that stage's file and follow it. The commands `/architecture-discovery`, `/architecture-options`, `/architecture-system`, and `/architecture-review` of earlier versions are now these stages: run `/architecture` and name the stage.

The stance is scale by stages: start with the smallest design that serves today's peak and the brief, and write down which measured signal justifies each next step. The infrastructure target has no default; the interview always asks.

## Resume where it stopped

Before starting, check what already exists and skip what is done:

| Stage | Done when |
| --- | --- |
| discovery | `architecture/brief.md` has `status: approved` |
| options | `architecture/options.md` has `status: approved` and a non-empty `choice` |
| system | `ARCHITECTURE.md` has `status: approved` and every cited ADR exists |
| review | the review report was given after the last change to code, infrastructure, or the contract |

Say in one line which stages are done and which one starts. If there is no code or infrastructure yet, stop after the system stage and say the review runs once there is something to compare.

## Stop points

The pipeline waits for the user and never decides for them:

- the interview answers and the brief approval (discovery),
- the choice of one option (options),
- the approval of `ARCHITECTURE.md` and its ADRs (system),
- any overwrite of an existing `ARCHITECTURE.md` (system).

Approval is the user's explicit word. Changing `status: draft` to `status: approved` without it is not allowed.

To revisit an approved stage (the system changed, the load changed, the user wants to reconsider), set that artifact back to `status: draft`; the stages after it are then revisited too, and an existing `ARCHITECTURE.md` changes only with the user's confirmation.

## After the contract

- `ARCHITECTURE.md` is read before specifying a feature and before building it.
- A task that needs a database, cache, queue, external service, or deploy unit the contract does not name stops and goes through the change-request section of `feature`.
- When a stage trigger is reached, run the system stage again to move to the next stage.

## Shared references

Shared files in [references/](references/):

- [architecture-md-format.md](references/architecture-md-format.md): the ten sections and their minimum content.
- [scaling-stages.md](references/scaling-stages.md): the usual progression and what justifies each step.
- [data-stores.md](references/data-stores.md), [caching.md](references/caching.md), [messaging.md](references/messaging.md), [patterns.md](references/patterns.md): the technical choices, each with when not to use it.
- [deploy.md](references/deploy.md), [observability.md](references/observability.md), [permissions.md](references/permissions.md): running it in production.
- [examples/](references/examples/): four worked case studies (URL shortener, ticket sales, live scoreboard, video platform).
- [CREDITS.md](references/CREDITS.md): sources and licenses.
