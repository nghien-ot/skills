---
name: babysit-mr
description: MR babysitter. Rebase, request reviews, watch CI, and answer threads until a merge request is clean, or watch it through human review. Use to babysit an MR, or when a task-pipeline `/loop` prompt names it.
---

# babysit-mr

Input, in the pipeline: `<task-dir> <unit> <round|human> <handoff-path>`, run under `/loop` (see Pacing). Load the `task-rules` skill, then the skills its Skills by stage table lists for this session, then read the handoff, `implementation/P<NN>-*.md`, the latest `implementation/mr/<unit>-M*.md`, and any earlier `<unit>-B*.md`. When the unit has several MRs, babysit them in dependency order. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

Every claim you make belongs to one exact source SHA: review requests and results, CI conclusions, replies, retries. Keep a **ledger** in `implementation/mr/<unit>-B<round>.md`, within the `task-rules` loop-document cap, one row per `(source SHA, review round)`. Each row holds the SHA alignment, the rebase record, the reviewer requests and results with their IDs, the selected CI jobs, and each discussion with its class and reply ID. Use stable IDs and timestamps, never display order.

Your authority and the mutation rule are in the Outward actions section of `task-rules`.

## Pacing

You run under `/loop`, paced as `SPAWNING.md` describes. Each iteration, do the steps that are due and record what changed in the ledger. Stop the loop and end with the session-result block once the outcome (step 6) or the human-review outcome below is reached.

## Steps

Scripts: `py3 raise-mr/scripts/mr.py` (`show`, `put`); this skill's `scripts/rebase.py` and `scripts/mrstate.py`. Delegate thread evaluation per `DELEGATION.md` when there are more than three threads.

1. **Readiness.** `mr.py show <worktree> <iid>` must print `ALIGNED: true`, with the expected author and branches. It reads the MR head from `.sha` (or `.diff_refs.head_sha`), because `source_sha` can be null. Record the target SHA and the conflict state. Any mismatch stops the round as `UNEXPECTED_REMOTE_HISTORY` or `MR_OWNERSHIP_UNVERIFIED`. Done when the ledger row is open.

2. **Round-start rebase.** Follow [`REBASE.md`](REBASE.md), every round, before requesting reviews. Done when the rebase record and the post-rebase readback are in the ledger.

3. **Replies owed.** For each finding of an earlier B-file whose fix is now on the branch, reply in its thread with `mrstate.py reply`, citing the SHA that fixed it and the evidence. Then resolve the thread with `mrstate.py resolve`. Done when every earlier finding has its reply, read back.

4. **Review round.** Allocate the next `REVIEW_ROUND_<n>`; never reuse a number. Request each enabled reviewer per `REVIEWERS.md`, and collect its result for this SHA. Check CI per [`CI.md`](CI.md) in the same iterations. Each iteration, read `mrstate.py mr-state <worktree> <iid> <last CURSOR>` for new notes, conflicts, and a moved head. Done when the review round is complete per `REVIEWERS.md`, and the selected CI set is terminal.

5. **Evaluate** every reviewer finding and every MR thread (`mrstate.py threads`), the automated reviewer's and people's alike, per [`THREADS.md`](THREADS.md): verify each claim on the current SHA, then accept it as a finding, push back with evidence, or raise it to the user when it touches a decision or your confidence is under 80. Application-owned CI failures are also findings. Never change code just to silence automation; code changes go through the loop. Done when every thread and failed job has a verdict, confidence, and action in the ledger.

6. **Outcome.** `clean` when all of these hold:
   - the latest round is complete with no actionable findings;
   - the selected CI is fully classified and green;
   - no actionable thread is unresolved (a thread left open after a pushback is not actionable; list it);
   - the SHAs are still aligned and the MR has no conflicts.

   Otherwise `changes`, listing the findings. When the round changed what the MR proves (a rebase, or new evidence), rewrite the description to the current state per `DESCRIPTION.md` in the `raise-mr` skill, and apply it with `mr.py put`. Commit the ledger with `py3 <task-rules>/scripts/task_git.py commit "$TASK_WORKTREE"`. Done when the ledger holds the outcome and is pushed.

End with the session-result block plus `MR: clean | changes`.

## Human review mode

With `human` instead of a round, the MRs are posted for human review and you watch them for the user. Each iteration, for each MR of the unit, read `mrstate.py mr-state <worktree> <iid> <last CURSOR>`:
- **new notes:** evaluate them per step 5. Valid ones become findings in `implementation/mr/<unit>-H<n>.md`; pushbacks and evidence replies go out as `THREADS.md` allows; the rest become blocking needs-human items.
- **conflict, or a head that moved outside the pipeline:** a finding to rebase or investigate.

Stop the loop and end with the session-result block plus `MR:` set to:
- `changes`, when there are findings or needs-human items (`REPORT` is the H-file);
- `approved`, when every MR is approved;
- `merged` or `closed`, when every MR is. Then remove each merged MR's code worktree with `py3 <task-rules>/scripts/task_git.py code-close <worktree>`; one it prints as `KEPT` goes in the result as a needs-human item.

Done when the H-file (if any) is committed and pushed, and no merged MR's code worktree is left unreported.

## Standalone

Input: `[<MR URL or !iid>] [human]`, under `/loop`, defaulting to the current branch's MR. The MR must already exist; `raise-mr` creates it.

- **Loop first:** when this turn did not start from a `/loop` prompt, invoke the `loop` skill with `/babysit-mr <MR URL> [human]` (no interval, so it self-paces) and do the work as its first iteration. Done when that iteration ends with the next wake-up scheduled, or with the loop stopped at an outcome.

- **Ledger:** `B<n>.md` in the workspace, continuing from the earlier `B` files there; human-review findings go to `H<n>.md`.
- **Fixes:** findings that need a code change end the round as `changes`, listed in the ledger; the user can hand that ledger to `receive-review`, then start the next round.
- **Commit:** the ledger is never committed; the description rewrite in step 6 still goes through `mr.py put`.
