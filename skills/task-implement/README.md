# task-implement

Worker for one implementation unit (one scope's spec) of the task pipeline. [`task-phase`](../task-phase/README.md) runs it as the unit's long-lived work role: the skill drives its first turn, and later rounds resume the same session to fix ruled findings.

## What it does

- Creates one worktree per MR in the plan's `## MR units`, at `../<repo-name>-<task-slug>-<MR-id>` on branch `<task-slug>/<MR-id>-<slug>` (`P03`, `P03b`, …). A branch is cut from the code branch of an MR it depends on (stacked, with the MR targeting that branch), or else from the default branch.
- Implements the spec test-first at its agreed seams (`task-rules/TDD.md`). Bug fixes start from a red reproduction loop (`DIAGNOSE.md`).
- Writes `implementation/P<NN>-<slug>.md`, covering the base commit, the MR target branch, commits, tests, and deviations from the spec.
- Measures each MR's real size before the test step, and splits one that is over its limit into stacked MRs.
- Every commit is pushed to the task's code branch as it lands, and the unit ends with its tests and typecheck passing, so the test step runs before any review. Testing and the MR come later in the loop ([`test-change`](../test-change/README.md), [`raise-mr`](../raise-mr/README.md)).

## Requirements

- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
