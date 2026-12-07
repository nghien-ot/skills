# task-phase

Coordinator for one phase of the task pipeline. [`task-orchestrate`](../task-orchestrate/README.md) runs it in a sub-session.

## What it does

- Splits the phase into units: discover is a single unit, plan has one unit per discovery, implement has one unit per spec. Each unit gets a base tag; all units share the task worktree and commit only their own files.
- Runs every unit through the loop: work → review, and for implement also test → raise MR → babysit. A step that fails sends the unit to receive-review and then back to review. A handoff document passes context between every pair of steps. The loop ends when the last step passes (review `satisfied` for discover and plan, babysit `clean` for implement). After 3 review rounds (2 fix attempts), any unresolved findings become a blocking item instead.
- **Feedback mode:** your gate feedback is mapped onto the units it touches (or turned into new units), and the loop runs again with your feedback as requirements. At plan, the grill answers about testing are written into each plan's `TEST-PLAN.md`. Comments from human reviewers on an MR restart their unit at the babysit step, where they go through the decision gate.
- Writes the phase `REPORT.md` and `REPORT.html`, then commits them.

## Requirements

- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
