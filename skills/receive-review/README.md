# receive-review

Receiver for review findings on your own branch. It takes a review, test, or MR findings file, an MR's threads, or your feedback. The task pipeline no longer uses it: there the unit's reviewer rules on every point and the work session fixes them (`task-rules/FIX.md`).

## What it does

- Rules on each finding: accept it, or reject it with a concrete reason. Your feedback points are always accepted; any point it can't satisfy becomes a blocking item.
- Fixes every accepted point in the change, following `task-rules/TDD.md` for code.
- Records a response line for each point in the workspace, and commits and pushes the fixes on the change's branch.

## Standalone

Run `/receive-review <findings>` with a review, test, or MR file from `~/.cache/agent-work/<repo>/<branch>/`, an MR (its unresolved threads), or points you write. It fixes the accepted points on the branch, commits, and pushes; replies on MR threads stay with `babysit-mr`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules.
