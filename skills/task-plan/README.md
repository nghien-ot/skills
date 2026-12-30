# task-plan

Worker for one plan unit (one scope from `discover/SCOPES.md`) of the task pipeline. [`task-phase`](../task-phase/README.md) runs it in round 1 of plan.

## What it does

Discovery-first, a lean hub, explicit decisions, and a plan that must be testable by running it.

- **Preflight** (`PREFLIGHT.md`): sources and a deviation register, a fresh `repo@sha` per repo, repo rules as design constraints, verified contracts and permissions, the UI answer, and a runnable local test path per unit.
- **Lean hub** (`HUB.md`): `PLAN.md` within its line budget, executive summary first, a "Decisions needed" table (🟢 decided, 🟡 working assumption, 🔴 needs you) with context links, one to three small diagrams each beside the decision it explains, and detail in `APPENDIX-*.md`.
- **Scope-bound:** reads only its scope's discoveries and never a sibling plan; a change needed outside the scope's files becomes a blocking `scope split` item.
- **MR boundaries** (`BOUNDARIES.md`): a scope ships as one or more small MRs (`P<NN>`, `P<NN>b`, …), one seam each, about 5 files and 200 hand-written lines per MR (10 files at most), real dependency edges only, parallel over stacked; refactor existing callers first, no dead code, primitive then one adoption per MR; a dependent MR starts once its prerequisite passes review.
- **UI plans** (`UI.md`): a design package, a frozen reference (route, frame, state, at the 4 audit screen sizes), a `## UI scope` block with a readiness line, and visual-audit scenarios for every design state and every state only the build has. Reference images stay in the evidence folder, never a repo. Uses the `writing-design-spec` skill.
- **Risks and test-plan evaluation** (`RISKS.md`): a risk register with mitigations and residual ratings, and a coverage matrix, scenario strength, and gaps for `TEST-PLAN.md`.
- Finishes on `task-rules/scripts/verify_plan.py`: citations that resolve, IDs that are defined, the hub's budget, every user story reaching a scenario, and each risk's `Proved by` resolving to a scenario, a monitor, or a rollback step, checked mechanically before the plan leaves the unit.
- Weighs up to 3 approaches using `task-rules/DESIGN.md`, synthesises `SPEC.md` (`SPEC-TEMPLATE.md`), and writes a proposed `TEST-PLAN.md`.
- The spec and test plan live only in the tracking repo. No one is in the session to confirm the test seams, so they become a blocking needs-human item you confirm at the plan-gate grill.

## Requirements

- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
