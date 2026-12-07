# task-plan

Worker for one plan unit (one discovery) of the task pipeline. [`task-phase`](../task-phase/README.md) runs it in round 1 of plan.

## What it does

Discovery-first, a lean hub, explicit decisions, and a plan that must be testable by running it.

- **Preflight** (`PREFLIGHT.md`): sources and a deviation register, a fresh `repo@sha` per repo, repo rules as design constraints, verified contracts, the UI answer, and a runnable local test path per unit.
- **Lean hub** (`HUB.md`): `PLAN.md` within its line budget, executive summary first, a "Decisions needed" table (🟢 decided, 🟡 working assumption, 🔴 needs you) with context links, and detail in `APPENDIX-*.md`.
- **MR boundaries** (`BOUNDARIES.md`): split by reviewable seam, about 5 files per MR (10 at most), real dependency edges only, parallel over stacked. A plan has one unit per repo it touches; a repo whose work is more than one unit becomes a blocking split recommendation for the grill.
- **UI plans** (`UI.md`): a design package, a frozen reference (route, frame, state, viewport), a `## UI scope` block with a readiness line, and visual-audit scenarios. Reference images stay in the evidence folder, never a repo. Uses the `writing-design-spec` skill.
- **Risks and test-plan evaluation** (`RISKS.md`): a risk register with mitigations and residual ratings, and a coverage matrix, scenario strength, and gaps for `TEST-PLAN.md`.
- Finishes on `task-rules/scripts/verify_plan.py`: citations that resolve, IDs that are defined, the hub's budget, and every user story reaching a scenario, checked mechanically before the plan leaves the unit.
- Weighs up to 3 approaches using `task-rules/DESIGN.md`, synthesises `SPEC.md` (`SPEC-TEMPLATE.md`), and writes a proposed `TEST-PLAN.md`.
- The spec and test plan live only in the tracking repo. No one is in the session to confirm the test seams, so they become a blocking needs-human item you confirm at the plan-gate grill.

## Requirements

- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
