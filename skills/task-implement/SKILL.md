---
name: task-implement
description: Implement worker: implement one spec test-first in its own code worktree.
disable-model-invocation: true
---

# task-implement

Input: `<task-dir> P<NN>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session first. Your brief carries the task statement and the `G` decisions that bind this plan; read `plans/P<NN>-<slug>/PLAN.md`, `SPEC.md`, and `TEST-PLAN.md`. You start in the task worktree, where your tracking files go (the `implement-P<NN>` unit's paths). Code goes only in the per-spec code worktrees from step 1.

## Steps

1. **Prepare.** For each repo the plan touches, run `py3 <task-rules>/scripts/task_git.py code-open <clone-url-or-name> <task-slug> P<NN>-<slug> [<from-ref>]`. Pass `<from-ref>` (the code branch of a plan this one depends on, named after the unit in your prompt) only when that dependency is in the same repo. Record the printed `WORKTREE`, `BRANCH`, and `BASE`. Done when every worktree is on its branch with a clean tree.

2. **Implement** inside those worktrees only, following `<task-rules>/TDD.md` at the seams that `SPEC.md` and `TEST-PLAN.md` agree on.
   - When the spec links tracker tickets, fetch them and state their titles first.
   - For a bug fix, first reproduce the bug with a loop that goes red (`<task-rules>/DIAGNOSE.md` phase 1), then fix it through phases 3–6.
   - Split the work into code-change tracks, one write scope per agent, as `DELEGATION.md` describes. Each brief carries the worktree, branch, base SHA, owned paths, its seams, and `TDD.md`.
   - Commit on the code branch as each slice lands, then run `py3 <task-rules>/scripts/task_git.py push <code-worktree>`, so every commit reaches the task's code branch. `raise-mr` opens the MR once the tests pass.

   Done when `TDD.md`'s done criterion holds.

3. **Write `implementation/P<NN>-<slug>.md`** with:
   - repo, worktree, branch, the `BASE` commit, and `TARGET`: the dependency's code branch for a stacked spec, otherwise the repo's default branch;
   - commits (hash and subject);
   - test and typecheck results;
   - deviations from the spec, each with its reason;
   - approaches tried and abandoned, each with why;
   - `## Needs human`.

   Commit it with `task_git.py commit "$TASK_WORKTREE"`. Done when every commit on the code branch is listed.

End with the session-result block.
