# review-change

Reviewer for one unit of the task pipeline: a plan or an implementation (discover has no review). [`task-phase`](../task-phase/README.md) runs it in one sub-session per unit, resumed every round, so a later round reads only the diff since its last review. An implementation is reviewed after its draft MRs are raised, one MR's diff at a time against its target branch, as the platform shows it.

## What it does

- Runs the two-axis review in `CODE-REVIEW.md` (smell baseline included) on everything the unit changed since its base tag (for implementation: since the code branch's base commit). Standards come from the tracking repo's rules; the spec is the unit's source: the scope's `SCOPES.md` row and its discoveries for plan, `SPEC.md` for implement.
- For a plan unit, reviews the scope's plan as a whole with six questions, the last one a consistency sweep across the plan's documents (`PLAN-REVIEW.md`); citation and format checks stay with the author's `verify_plan.py`.
- For an implementation that changes a rendered surface, requires the finished visual audit from [`test-change`](../test-change/README.md); a missing or failing one is a hard finding.
- Is the unit's one judge: rules on each finding the worker disputed, and on every outside point (MR threads from the automated reviewer or people, tester notes), accepting it as a finding or rejecting it with the evidence the babysitter replies with.
- Writes `<phase>/reviews/<unit>-R<n>.md` with numbered findings and a verdict. The verdict is `satisfied` only when no hard Standards violation, no Spec gap, and no unaddressed user feedback remains.

## Standalone

Run `/review-change [<MR URL or !iid>] [<spec>]` on any feature branch. It reviews the diff since the merge base against the spec it pins (what you say, the MR description, or the ticket), or on Standards alone when there is none. The review file goes to `~/.cache/agent-work/<repo>/<branch>/`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

- Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
