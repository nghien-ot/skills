# review-change

Reviewer for one unit of the task pipeline: a discovery, a plan, or an implementation. [`task-phase`](../task-phase/README.md) runs it in a fresh sub-session for each round.

## What it does

- Runs the two-axis review in `CODE-REVIEW.md` (smell baseline included) on everything the unit changed since its base tag (for implementation: since the code branch's base commit). Standards come from the tracking repo's rules; the spec is the unit's source: the brief for discover, the discovery for plan, `SPEC.md` for implement.
- For a plan unit, runs `verify_plan.py` first and carries its findings into the Standards axis, so the review's judgement goes to what a script cannot see.
- Decides on each finding the receiver rejected in the previous round.
- Writes `<phase>/reviews/<unit>-R<n>.md` with numbered findings and a verdict. The verdict is `satisfied` only when no hard Standards violation, no Spec gap, and no unaddressed user feedback remains.
- **Plan units** (`PLAN-REVIEW.md`): also checks consistency across hub, appendices, spec, and test plan; `repo@sha` on findings; seams and sizes; runnable test paths; risk mitigations; and test-plan coverage.

## Standalone

Run `/review-change [<MR URL or !iid>] [<spec>]` on any feature branch. It reviews the diff since the merge base against the spec it pins (what you say, the MR description, or the ticket), or on Standards alone when there is none. The review file goes to `~/.cache/agent-work/<repo>/<branch>/`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

- Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
