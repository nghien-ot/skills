# receive-review

Receiver for one unit of the task pipeline. It takes a review, test, or MR findings file, or your feedback, and [`task-phase`](../task-phase/README.md) runs it in a fresh sub-session.

## What it does

- Rules on each finding: accept it, or reject it with a concrete reason. Your feedback points are always accepted; any point it can't satisfy becomes a blocking item.
- Fixes every accepted point in the unit's artifacts or code, following `task-rules/TDD.md` for code.
- Records a response line for each point and commits and pushes its unit's files on the task branch (and the code branch for implementation).

## Standalone

Run `/receive-review <findings>` with a review, test, or MR file from `~/.cache/agent-work/<repo>/<branch>/`, an MR (its unresolved threads), or points you write. It fixes the accepted points on the branch, commits, and pushes; replies on MR threads stay with `babysit-mr`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
