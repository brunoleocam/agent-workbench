---
name: ui-ux
description: Designs and builds a user interface for a defined task, with empty, error, and loading states, gesture motion, and 2 or 3 variants when the choice is open. Use when creating or comparing a screen, flow, or component (criar UI, tela, fluxo, variantes, animação, gesto).
---

# Create UI/UX

Builds the interface. If the goal itself is still open, use `brainstorm` first.

## Comparing variants

When the user wants to compare UIs or interactions before choosing (and the visual identity is already set; a new identity goes through `/design`):

1. Write the user's task, the success criterion, and the constraint (existing design system, content, deadline).
2. Produce 2 or 3 variants within the existing design system. For each: what changes, the trade-off, and how to observe whether it worked.
3. Recommend one and wait for the user to choose. Only the chosen variant goes into the code, built with the steps below.

## Building

1. Read the visual contract before building:
   - If `design/DESIGN.md` exists, read it, `design/tokens.css`, and `design/pages/<page>.md` when present; the page exception wins for that page. Use only the declared tokens for color, font, spacing, radius, shadow, and duration. No raw values in components.
   - If there is no `DESIGN.md` and the task creates a new visual interface (a new product, site, or screen with no visual system of its own), recommend running `/design` first and wait for the user's decision.
   - A small change in an interface that already has its own visual system goes ahead without that recommendation; follow the system that is there.
   - Do not change `DESIGN.md`, `design/tokens.css`, or `design/pages/` while building a screen. If the screen needs something the contract does not have (a new color, a component state, a density), stop and go back to `design` with the user.
2. Name the user's task and the success state.
3. If the repo has a design system or component library, reuse its components, spacing, and tone. Do not replace the system.
4. Cover the empty, loading, error, and success states. Each with the user's next step. Write the text following the microcopy rules in `skills/design/references/microcopy.md` of the plugin.
5. Controls with an accessible name, keyboard focus, and readable contrast.
6. Implement from the spec or the plan. Follow the test-first cycle of `implementation` where the interface logic is testable. Drag, swipe, sheets, and spring animation follow the motion reference [references/apple-design/README.md](references/apple-design/README.md).
7. Before delivering, run the anti-slop lint on the changed files: `python <plugin>/agent-system/scripts/lint_design.py <files>` (or `.agent-system/scripts/lint_design.py` after the init). No P0 may remain open. Then run `design-review` on the screen, or send it to the `design-reviewer` agent for an independent review. Never claim a review result the reviewer did not give in the current cycle.
8. In a web application, verify the flow in the browser: click, type, submit, navigate. A screenshot alone does not close the task. Also check the other screen that reads the same state.

Do not create `AGENTS.md`. Do not commit unless the user asks.
