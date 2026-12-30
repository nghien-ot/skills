# Round-start rebase

Every review round reviews the branch on top of the current target. At the start of each round, rebase without condition: don't gate it on conflict metadata, `merge-base`, or how far behind the branch looks. An authoritative conflict triggers a rebase at any time. Between the start of a round and its completion, history is rewritten only to repair a conflict. Target movement that happens during a round waits for the next round's start.

Two cases come before that rule. An approved MR that the platform reports mergeable is never updated: no rebase, no merge, no push, even when it is behind its target or the MR below it merged. A stacked MR whose lower MR was squash-merged (the platform has retargeted it to the default branch) is updated by merging the target in, never by replaying its commits: a replay re-applies the lower MR's original commits on top of their squash and conflicts.

The rebase is authorized only while all of these hold:
- the MR is open and authored by the current user;
- the branch is the unit's own branch, not a default branch;
- the worktree is clean;
- local, fetched-remote, and MR SHAs match;
- the rebase only resolves integration mechanics: no product, ownership, destructive, or configuration decision.

## Steps

`scripts/rebase.py` runs the mechanics and prints each outcome by name (`REBASE_PRODUCED_NO_CHANGE`, `REBASED`, `MERGED`, `CONFLICT`, `UNEXPECTED_REMOTE_HISTORY`, `REBASE_PUBLICATION_UNVERIFIED`); act on the printed name.

1. `rebase.py start <worktree> <target-branch>`. This verifies a clean tree and that local equals remote, fetches, records `PRE` and `TARGET`, and rebases. It prints `REBASE_PRODUCED_NO_CHANGE`, `REBASED <sha>`, or `CONFLICT <paths>`.

   A stacked MR whose lower MR was squash-merged first runs `py3 <task-rules>/scripts/stack_check.py <worktree> <lower-head-sha> <target-branch>`; the lower MR's head is its `sha` in the platform API (when it is missing, `git fetch origin refs/pull/<lower-iid>/head` on GitHub, `refs/merge-requests/<lower-iid>/head` on GitLab). `VERDICT: ok`: run `rebase.py start <worktree> <target-branch> --merge`, which merges the target in and prints `MERGED <sha>` in place of `REBASED`. `split-overlap`: stop; it is a split error for the worker, never a conflict to resolve in this step.
2. **On `CONFLICT`** (the rebase is left paused): resolve only unambiguous conflicts, keeping both the target's current behaviour and the task's intended behaviour, tests, commit subjects, and trailers. Then `git add` and `git rebase --continue` (after `--merge`: `git commit --no-edit`). A resolution that needs a decision means `git rebase --abort` (or `git merge --abort`), then stop as `REBASE_CONFLICT_AMBIGUOUS`.
3. When the rebase changed the SHA: inspect the full target-to-HEAD diff, run the unit's test suites, then `rebase.py publish <worktree> <PRE>`. After a merge it runs a normal push, since the new head descends from `PRE`; after a rebase it runs the exact-lease push (`--force-with-lease=refs/heads/<branch>:<PRE>`). Either way it reads back the result. With `REBASE_PRODUCED_NO_CHANGE`, nothing is published.
4. Read back with `mr.py show <worktree> <iid>`: it must show `ALIGNED: true` and `CONFLICTS: false`.
5. **Evidence after a SHA change:** run `rebase.py compare <worktree> <old-base> <old-sha> <new-base>`.
   - `UNIT_COMMITS: unchanged` and `TARGET_TOUCHED: no`: the before/after evidence carries over. Note the new SHA and the new base beside the evidence's SHAs in the ledger.
   - `TARGET_TOUCHED: yes`: the outcome is `changes`, with the finding `rerun test-change on the new base`, because the problem must still show there.
   - Anything else: the outcome is `changes`, with the finding `rerun test-change at <new SHA>`.

   Review and CI evidence from the old SHA never carries over.

A rebase that changes the SHA uses up the round. When the target keeps moving so that rounds are consumed by rebases rather than by progress, report `TARGET_MOVING_FASTER_THAN_ROUNDS`, with the target SHAs observed.
