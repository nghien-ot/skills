---
name: task-implement
description: Use when a planned scope is ready to build, because its spec must ship test-first as the small MRs its plan lists, each proven before review.
disable-model-invocation: true
---

# task-implement

Input: `<task-dir> P<NN>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session first. Your brief carries the task statement and the `G` decisions that bind this plan; read `plans/P<NN>-<slug>/PLAN.md`, `SPEC.md`, and `TEST-PLAN.md`. You start in the task worktree, where your tracking files go (the `implement-P<NN>` unit's paths). Code goes only in the per-MR code worktrees from step 1.

## Steps

1. **Prepare.** For each row of the plan's `## MR units` (IDs `P<NN>`, `P<NN>b`, …), run `py3 <task-rules>/scripts/task_git.py code-open <clone-url-or-name> <task-slug> <MR-id>-<slug> [<from-ref>]`. Pass `<from-ref>` only for a same-repo dependency: the branch of the MR the row depends on, or the code branch of a plan this one depends on, named after the unit in your prompt. Record the printed `WORKTREE`, `BRANCH`, and `BASE`. A fix round that splits an MR into stacked MRs opens each new MR the same way, from this session, with `<from-ref>` set to the branch it stacks on, before any agent writes to it: `code-open` grants you the worktree it makes, so a worktree made with plain `git worktree add`, by you or an agent, stays refused to you. A new worktree has no installed dependencies, and a code-change agent cannot reach the shared clone's, so run the repo's own setup (its `make setup`, or the install its README or AGENTS.md names) in each worktree yourself. Done when every worktree is on its branch with a clean tree and its setup exited 0.

2. **Implement** inside those worktrees only, following `<task-rules>/TDD.md` at the seams that `SPEC.md` and `TEST-PLAN.md` agree on.
   - When the spec links tracker tickets, fetch them and state their titles first.
   - For a bug fix, first reproduce the bug with a loop that goes red (`<task-rules>/DIAGNOSE.md` phase 1), then fix it through phases 3–6.
   - Split the work into code-change tracks, one write scope per agent, as `DELEGATION.md` describes. Each brief carries the worktree, branch, base SHA, owned paths, its seams, and `TDD.md`.
   - Commit on the code branch as each slice lands, then run `py3 <task-rules>/scripts/task_git.py push <code-worktree>`, so every commit reaches the task's code branch. `raise-mr` opens the MR once the tests pass.

   Keep each MR's diff inside its row's seam and size; work that outgrows its row becomes a deviation in step 3, never a silent extra.

   Once its slices are pushed, measure each MR's real size with `git diff --numstat <TARGET>...HEAD`, leaving out tests and generated code. An MR past the size its row allows (the cap in `task-plan/BOUNDARIES.md` when the row names none) splits now into stacked MRs that each stand alone as `BOUNDARIES.md` defines, each opened with `code-open` as in step 1: a split after the test step costs the tests, the MRs, and the review again. When a `G` decision caps the number of MRs so the split cannot fit, raise it as a `[blocking]` item before ending the turn.

   For each stacked MR, run `py3 <task-rules>/scripts/stack_check.py <code-worktree> <dependency-branch> <default-branch>` once its slices are pushed, and again after any change to the branch it stacks on. `VERDICT: split-overlap` lists the regions both MRs change: move each change into the MR that owns the region (the dependency, when it added the lines), or the whole file into one MR, and run it again. Never leave the overlap for a merge to resolve later.

   Done when every MR is measured and within its size (or its blocking item is raised), every stacked MR's stack check prints `VERDICT: ok`, and `TDD.md`'s done criterion holds in every worktree: its tests and typecheck pass on the pushed head, so the test step receives a change already shown to work.

3. **Write `implementation/P<NN>-<slug>.md`** with:
   - per MR: its ID, repo, worktree, branch, measured size, the `BASE` commit, and `TARGET`: the branch it stacks on, with its stack check's `VERDICT`, otherwise the repo's default branch;
   - commits (hash and subject);
   - test and typecheck results;
   - deviations from the spec, each with its reason;
   - approaches tried and abandoned, each with why;
   - `## Needs human`.

   Commit it with `task_git.py commit "$TASK_WORKTREE"`. Done when every commit on the code branch is listed.

End with the session-result block.

## Later rounds

You are the unit's worker for the whole scope: every later round resumes this session with `Round <r>: fix <findings-path>`. Follow `<task-rules>/FIX.md` then, in place of the steps above; the change is already in your context.
