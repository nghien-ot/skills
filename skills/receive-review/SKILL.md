---
name: receive-review
description: Review receiver. Rule on each finding or feedback point, fix the accepted ones, and commit. Use when review findings, test failures, or MR threads need acting on, or for a task-pipeline unit.
---

# receive-review

Input, in the pipeline: `<task-dir> <unit> <findings-path> <handoff-path>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session, then read the handoff and the findings. You run in your unit's scope (`SPAWNING.md`): the code worktree for an `implement` unit, the task worktree otherwise. For `implement` units, code changes go in the code worktrees named in `implementation/P<NN>-*.md`. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

The findings come from a review file (`<phase>/reviews/<unit>-R<n>.md`), a test file (`implementation/tests/<unit>-T<n>.md`), an MR file or babysit ledger (`implementation/mr/<unit>-M<n>.md`, `<unit>-B<n>.md`), or the user's feedback (`feedback/<NN>-<phase>.md`).

## Steps

1. **Evaluate each point** against the unit's spec (the table in `review-change` step 1 names it) and the task statement in your brief:
   - Reviewer finding, test failure, or pipeline/bot finding: `accept`, or `reject` with a concrete reason (the finding is wrong, out of scope, or conflicts with a recorded decision).
   - User feedback point: always `accept`. A point you cannot satisfy becomes a `blocking` needs-human item saying why.

   Done when every point has a ruling.

2. **Fix every accepted point** in the unit's own artifacts (its discovery files, `PLAN.md`/`SPEC.md`, or code plus result file). In code, follow `<task-rules>/TDD.md` at the agreed seams (and `DIAGNOSE.md` phases 3–6 for a bug), then run the tests the change touches. For a test finding, make the exact case it names go red on the unfixed code (the bare assertion, the vacuous pass, the skipped line), and read what a plain run prints. Done when every accepted point is addressed, and the claim each one corrects reads the same in every file of the unit and in every gate decision (`G-<n>`, `DEC<n>`) in `TASK.md` that bears on it: grep the claim's wording across the whole artifact set, not only the cited line, and fix each hit. Every `path:line@sha` cite you add or touch is opened at that line and read to confirm it shows the claim, and a grep for cites missing their `@sha` comes back empty.

3. **Record and commit.** Append a `## Response` section to the findings file, one line per point: ID, ruling, and what changed or why not. For user feedback, append to `<phase>/reviews/<unit>-feedback.md` instead. Commit your unit's paths with `task_git.py commit "$TASK_WORKTREE"`. For `implement`, also commit on the code branches and push each one with `task_git.py push <code-worktree>`.

End with the session-result block.

## Standalone

Input: `<findings>`: a workspace file (`R`, `T`, `M`, `B`, or `H`), an MR (its unresolved threads, read with `py3 babysit-mr/scripts/mrstate.py threads`), or points the user gives. Points the user gives count as user feedback.

- **Spec:** the one `STANDALONE.md` pins.
- **Record:** append `## Response` to the workspace file; for MR threads or the user's points, write it to `F<n>.md` in the workspace. Commit the fixes on the change's branch with `git` and push.
- **MR threads:** replying and resolving are `babysit-mr`'s to do (`OUTWARD.md`). List the reply each thread should get in your summary.
