---
name: design
description: Design pipeline for a new product, site, or screen, or one of its stages: interview and brief, three rendered directions, DESIGN.md with tokens, review. Use for a new interface without an approved DESIGN.md, or to redo the brief, directions, or DESIGN.md (design, identidade visual, tokens).
---

# Design

Four stages, in this order. Read each stage's file when you reach it, not before:

1. [Discovery](references/stage-1-discovery.md): a short interview with recommended answers, producing `design/brief.md`.
2. [Directions](references/stage-2-directions.md): three structurally different directions in `design/directions/`, chosen by the user.
3. [Design system](references/stage-3-system.md): `DESIGN.md` and `design/tokens.css` from the chosen direction.
4. [design-review](../design-review/SKILL.md): self-critique, checklist, and lint on the chosen direction.

Use it before building screens for a new visual interface. For a small change in an interface that already has its own visual system, use `ui-ux` directly.

To re-enter one stage (the user asks for a new brief, another round of directions, a change to a direction, or an update to `DESIGN.md`), read only that stage's file and follow it. The commands `/design-discovery`, `/design-directions`, and `/design-system` of earlier versions are now these stages: run `/design` and name the stage.

## Resume where it stopped

Before starting, check what already exists and skip what is done:

| Stage | Done when |
| --- | --- |
| discovery | `design/brief.md` has `status: approved` |
| directions | `design/directions/` has `a.html`, `b.html`, `c.html`, and the user has named one |
| design system | `DESIGN.md` has `status: approved` and `design/tokens.css` exists |
| review | the review report was given after the last change to the chosen direction |

Say in one line which stages are done and which one starts.

The pipeline writes only in `design/` (`design/brief.md`, `design/directions/`, `design/pages/`, `design/tokens.css`, `design/DESIGN.md`), never at the project root and never app code; screens are built afterwards with `ui-ux`.

## Stop points

The pipeline waits for the user at three points and never decides for them:

- the interview answers and the brief approval (discovery),
- the choice of one direction and its adjustments (directions),
- the approval of `DESIGN.md` (design system).

Approval is the user's explicit word. Changing `status: draft` to `status: approved` without it is not allowed.

## Shared references

All stages use the shared files in `references/`:

- [anti-slop.md](references/anti-slop.md): what the lint blocks and warns about, the structural tells, and the 80/20 rule.
- [design-md-format.md](references/design-md-format.md): the nine sections of `DESIGN.md`.
- [microcopy.md](references/microcopy.md): labels, headings, errors, and empty states.
- [examples/](references/examples/editorial-calm.md): four complete `DESIGN.md` files for fictional products.
- [CREDITS.md](references/CREDITS.md): sources and licenses.

The lint is `agent-system/scripts/lint_design.py` in the plugin, or `.agent-system/scripts/lint_design.py` in a project after the init.

## After the pipeline

Build screens one at a time with `ui-ux`. Each screen reads `DESIGN.md` and the tokens, runs the lint, and goes through `design-review` before delivery (the `design-reviewer` agent when an independent review is wanted). Drag, swipe, sheets, and springs follow the motion reference of `ui-ux` ([../ui-ux/references/apple-design/README.md](../ui-ux/references/apple-design/README.md)).

## Done when

`design/brief.md` and `DESIGN.md` are approved, `design/tokens.css` matches `DESIGN.md`, and the review of the chosen direction has no open P0.
