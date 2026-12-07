# writing-design-spec

Writes an evidence-linked design specification for UI work from a design-tool file, a mockup, or a rendered artifact (plus an optional PRD), so an engineer can implement it without reopening the source.

## What it does

- Runs a phase-gated, read-only workflow: explore, lean tree, scope gate (you confirm scope), focused exploration with one packet per component, then `design/DESIGN.md` for your review.
- Classifies every visible value as `Fixed`, `State`, or `Props` with one owner, after a rendered-value completeness gate, and keeps open points as numbered `Q-###` questions and `A-###` assumptions in `design/QUESTIONS.md`.
- Freezes one reference (route or frame, state, target viewport) and compares the integrated render against it; visual claims rest on paired renders plus human review, never on DOM or geometry checks.
- Uses scope-qualified readiness tokens (`EVIDENCE_READY`, `BOUNDARY_ONLY`, `BLOCKED: VISUAL_EVIDENCE_MISSING`, and others).
- Files: `PROCEDURE-1.md`…`PROCEDURE-6.md` (detail per workflow step), `PROCEDURE-SHARED.md` (shared rules), `COMPONENT-TEMPLATE.md` (the component packet), `PAGE-SPEC-TEMPLATE.md` (the page-spec headings).

## Pipeline use

[`task-plan`](../task-plan/README.md) loads it for a rendered surface (`UI.md`); [`test-change`](../test-change/README.md) runs the visual audit against the frozen reference. Reference images stay in the evidence folder, never a repo.

## Requirements

- The [`hitl`](../hitl/README.md) skill, with a chat transport set up, for the scope gate.
- Read-only access to the design source (the design tool's read-only API or export, or `task-rules/scripts/browser.py` for a mockup or live page).

## Install

```sh
npx skills add nghien-ot/skills --skill writing-design-spec -g
```
