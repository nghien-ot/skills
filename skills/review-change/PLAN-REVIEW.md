# Plan review

For `plan-P<NN>` units, review the scope's plan as one whole: read `PLAN.md`, its appendices, `SPEC.md`, `TEST-PLAN.md`, and `design/` when present, then answer the six questions below. Each answer is `yes`, or a finding that names what would change in the built or tested result. Report findings; the receiver fixes them.

1. **Does it solve the scope?** Every discovery in the scope's `SCOPES.md` row and every `G` decision that binds it is handled, and each acceptance condition is concrete enough for a test to check.
2. **Is the approach right for the code as it is?** Each current-state claim the approach rests on holds at its cited `repo@sha`, the contracts it uses exist as described, and it fits the target repo's own rules.
3. **Does it stay inside its scope?** It changes only the files and contracts its `SCOPES.md` row owns, and each MR in `## MR units` meets `task-plan/BOUNDARIES.md`: one seam, within size, standing alone, real dependency edges only. Judge what it reuses from or shares with another scope against the `SCOPES.md` rows alone, since a unit never reads its sibling plans (`task-plan` step 1). Where the rows leave an overlap unsettled, the fix is a `blocking` scope-split needs-human item, never alignment with a sibling plan's text.
4. **Is it safe?** Every risk has a mitigation and a proof, and every residual `medium` or `high` risk has its needs-human item.
5. **Can the tests prove it?** Each acceptance condition and each risk's proof has a scenario in `TEST-PLAN.md` that would fail without the change. For a rendered surface, every design state and impl-only state has a visual-audit scenario per `task-plan/UI.md`.
6. **Does it agree with itself?** Look for:
   - a contradiction between the hub, an appendix, `SPEC.md`, `TEST-PLAN.md`, and `design/`;
   - an appendix or test naming a file, package, or MR the hub's architecture or `## MR units` does not have, and an appendix the hub's index misses;
   - an open question another document already answers, or a `Q-###` that contradicts a hub decision or is missing from it;
   - a design element dropped or changed with no deviation-register entry;
   - detail in the hub that belongs in an appendix (code skeletons, config, test matrices), or an unresolved design question hidden in an appendix;
   - a step given to the user that a standing authorization in the task or repo rules lets the agent do, or a claim about who must do something that its cited source does not state.

Done when all six questions have an answer.
