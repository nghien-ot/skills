# task-phase

Coordinator for one phase of the task pipeline. [`task-orchestrate`](../task-orchestrate/README.md) runs it in a sub-session.

## What it does

- Splits the phase into units: discover is a single unit, plan and implement have one unit per scope in `discover/SCOPES.md`. Each unit gets a base tag; all units share the task worktree and commit only their own files.
- Runs every unit through the loop: discover is work only; plan is work → review; implement is work → test → draft MR → review of each MR's diff → babysit, which marks the MR ready when clean. Each step is one long-lived **scope role** for the unit (`implement-P01-work`, `-test`, `-review`, `-mr`, `-babysit`), resumed every round and never reset, so a later round re-reads only what changed and no handoff documents pass between steps. The work session is the only one that changes the unit: failing tests, CI, and rebase conflicts go straight to it, while MR threads (the automated reviewer, people) and tester notes go to the reviewer, which accepts or rejects each, and only accepted points reach the work session. The loop has no round cap: it ends when the last step passes (the work result for discover, review `satisfied` for plan, babysit `clean` for implement), or when the unit reaches a blocking decision only the user can make.
- **Feedback mode:** your gate feedback is mapped onto the units it touches (or turned into new units), and the loop runs again with your feedback as requirements. At plan, the grill answers about testing are written into each plan's `TEST-PLAN.md`. Comments from human reviewers on an MR restart their unit at the review step, where the reviewer rules on each.
- Writes the phase `REPORT.md` and `REPORT.html`, then commits them.

## Requirements

- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
