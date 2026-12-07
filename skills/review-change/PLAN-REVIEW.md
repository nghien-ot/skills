# Plan review

For `plan-P<NN>` units, in every round, count each of these as a Spec finding. Read `PLAN.md`, its appendices, `SPEC.md`, `TEST-PLAN.md`, and `design/` when present. Report findings; the receiver fixes them.

- Contradictions between documents (hub vs appendix, spec vs test plan, `G` decision vs plan).
- Tasks, files, or modules that do not match the architecture in `PLAN.md`.
- An open question implicitly answered elsewhere but not marked resolved; implementation detail left in the hub that belongs in an appendix; a missing appendix reference.
- An unmet done criterion of `task-plan/PREFLIGHT.md`, `BOUNDARIES.md`, `RISKS.md`, or (for a rendered surface) `UI.md`: preflight items not recorded; a unit with more than one seam or past the size limit without a named reason; a risk-register or test-plan-evaluation gap per `RISKS.md`; a missing `## UI scope` block or design state without an audit scenario.
- The hub past its budget (`task-plan/HUB.md`), or an unresolved design question hiding in an appendix.
- A 🟢/🟡/🔴 marker that disagrees with its `G` decision or needs-human item, or a decision row without its context link.
- A current-state finding with no `repo@sha`, or a decision that conflicts with the target repo's own rules.
- A dependency edge that is only review convenience; an `## MR units` table with two units for one repo (that is a follow-up unit), a repo the plan touches with no row, or two units whose files overlap.
- A residual `medium` or `high` risk without its needs-human item.
- A step or prerequisite assigned to the user that a standing authorization in the repo's rules already lets the agent do, or a claim about who must do something that its cited source does not state.

Done when every item above has been checked against the reviewed files and each hit is a finding.
