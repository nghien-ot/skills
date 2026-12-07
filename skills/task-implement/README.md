# task-implement

Worker for one implementation unit (one spec) of the task pipeline. [`task-phase`](../task-phase/README.md) runs it in round 1 of implement.

## What it does

- Creates a worktree at `../<repo-name>-<task-slug>-P<NN>` on branch `<task-slug>/P<NN>-<slug>`. The branch is cut from the code branch of a spec it depends on (stacked, with the MR targeting that branch), or else from the default branch.
- Implements the spec test-first at its agreed seams (`task-rules/TDD.md`). Bug fixes start from a red reproduction loop (`DIAGNOSE.md`).
- Writes `implementation/P<NN>-<slug>.md`, covering the base commit, the MR target branch, commits, tests, and deviations from the spec.
- Every commit is pushed to the task's code branch as it lands. Testing and the MR come later in the loop ([`test-change`](../test-change/README.md), [`raise-mr`](../raise-mr/README.md)).

## Requirements

- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
