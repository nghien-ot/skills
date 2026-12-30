---
name: babysit-mr
description: Use when an MR must be driven to merge-ready or watched through human review, because rebases, CI, and open threads stall it otherwise. Loops until clean.
---

# babysit-mr

Input, in the pipeline: `<task-dir> <unit> <round|human> [<review-file>]`, run under `/loop` (see Pacing). Load the `task-rules` skill, then the skills its Skills by stage table lists for this session, then read `implementation/P<NN>-*.md`, the latest `implementation/mr/<unit>-M*.md`, and any earlier `<unit>-B*.md`. When the unit has several MRs, babysit them in dependency order. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

Every claim you make belongs to one exact source SHA: review requests and results, CI conclusions, replies, retries. Keep a **ledger** in `implementation/mr/<unit>-B<round>.md`, within the `task-rules` loop-document cap, one row per `(source SHA, review round)`. Each row holds the SHA alignment, the rebase record, the reviewer requests and results with their IDs, the selected CI jobs, and each discussion with its class and reply ID. Use stable IDs and timestamps, never display order.

Your authority and the mutation rule are in the Outward actions section of `task-rules`.

## Pacing

You run under `/loop`, paced as the `spawn-session` skill sets (Wait and close out). Each iteration, do the steps that are due and record what changed in the ledger. Stop the loop and end with the session-result block once the outcome (step 6) or the human-review outcome below is reached.

## Steps

Scripts: `py3 raise-mr/scripts/mr.py` (`show`, `put`, `undraft`); this skill's `scripts/rebase.py` and `scripts/mrstate.py`. Delegate thread evaluation per `DELEGATION.md` when there are more than three threads.

1. **Readiness.** `mr.py show <worktree> <iid>` must print `ALIGNED: true`, with the expected author and branches. It reads the MR head from `.sha` (or `.diff_refs.head_sha`), because `source_sha` can be null. Record the target SHA and the conflict state. Any mismatch stops the round as `UNEXPECTED_REMOTE_HISTORY` or `MR_OWNERSHIP_UNVERIFIED`. Done when the ledger row is open.

2. **Round-start rebase.** Follow [`REBASE.md`](REBASE.md), every round, before requesting reviews. Done when the rebase record and the post-rebase readback are in the ledger.

3. **Replies owed.** Each thread of an earlier B- or H-file gets the reply its ruling calls for (`THREADS.md`): an accepted one, once its fix is on the branch, a reply citing the fixing SHA and the evidence, then `mrstate.py resolve`; a rejected one, one pushback with the reviewer's evidence, then `mrstate.py resolve`. Send each with `mrstate.py reply`. In the pipeline the rulings are in the review file your prompt names. Done when every ruled thread has its reply and is resolved, read back.

4. **Review round.** Allocate the next `REVIEW_ROUND_<n>`; never reuse a number. Request each enabled reviewer per `REVIEWERS.md`, and collect its result for this SHA. Check CI per [`CI.md`](CI.md) in the same iterations. Each iteration, read `mrstate.py mr-state <worktree> <iid> <last CURSOR>` for new notes, conflicts, and a moved head. Done when the review round is complete per `REVIEWERS.md`, and the selected CI set is terminal.

5. **Collect** every new reviewer finding and MR thread (`mrstate.py threads`), the automated reviewer's and people's alike, as a claim per [`THREADS.md`](THREADS.md) step 1, with its discussion ID. In the pipeline you state claims and the unit's reviewer rules on them; standalone, rule on each yourself per THREADS.md. Application-owned CI failures and rebase conflicts are facts, listed as findings for the worker. Never change code just to silence automation; code changes go through the loop. Done when every new thread has its claim and every failed job its finding in the ledger.

6. **Outcome.** `clean` when all of these hold:
   - the latest round is complete with no actionable findings, and no new thread waits for a ruling;
   - the selected CI is fully classified and green;
   - every thread has a reply and is resolved: a pushback resolves its thread too, so an open thread always means work is left;
   - the SHAs are still aligned and the MR has no conflicts.

   On `clean` in the pipeline, mark each draft MR of the unit ready with `py3 raise-mr/scripts/mr.py undraft <worktree> <iid>`; it prints `DRAFT: false` after a readback. Never re-draft an MR once it is ready.

   Otherwise `changes`, listing the findings and the claims waiting for a ruling. When the round changed what the MR proves (a rebase, or new evidence), rewrite the description to the current state per `DESCRIPTION.md` in the `raise-mr` skill, and apply it with `mr.py put`. Commit the ledger with `py3 <task-rules>/scripts/task_git.py commit "$TASK_WORKTREE"`. Done when the ledger holds the outcome and is pushed, and on `clean` every MR of the unit reads `DRAFT: false`.

End with the session-result block plus `MR: clean | changes`. `MR:` carries the outcome; `STATUS:` stays `done` (or `blocked`/`failed`), since any other word fails the turn.

## Human review mode

With `human` instead of a round, the MRs are posted for human review and you watch them for the user. Each iteration, for each MR of the unit, read `mrstate.py mr-state <worktree> <iid> <last CURSOR>`:
- **new notes:** collect them per step 5 into `implementation/mr/<unit>-H<n>.md`, as claims for the unit's reviewer. Once a review file has ruled on them (your next turn's prompt names it), reply per step 3.
- **conflict, or a head that moved outside the pipeline:** a finding to rebase or investigate. An approved MR that the platform reports mergeable is never rebased or pushed, even when it is behind its target or its base merged.

Stop the loop and end with the session-result block plus `MR:` set to:
- `changes`, when there are claims, findings, or needs-human items (`REPORT` is the H-file);
- `approved`, when every MR is approved;
- `merged` or `closed`, when every MR is. Then remove each merged MR's code worktree with `py3 <task-rules>/scripts/task_git.py code-close <worktree>`; one it prints as `KEPT` goes in the result as a needs-human item.

Done when the H-file (if any) is committed and pushed, and no merged MR's code worktree is left unreported.

## Standalone

Input: `[<MR URL or !iid>] [human]`, under `/loop`, defaulting to the current branch's MR. The MR must already exist; `raise-mr` creates it.

- **Loop first:** when this turn did not start from a `/loop` prompt, invoke the `loop` skill with `/babysit-mr <MR URL> [human]` (no interval, so it self-paces) and do the work as its first iteration. Done when that iteration ends with the next wake-up scheduled, or with the loop stopped at an outcome.

- **Ledger:** `B<n>.md` in the workspace, continuing from the earlier `B` files there; human-review findings go to `H<n>.md`.
- **Fixes:** you rule on each thread yourself (`THREADS.md`); findings that need a code change end the round as `changes`, listed in the ledger; the user can hand that ledger to `receive-review`, then start the next round.
- **Commit:** the ledger is never committed; the description rewrite in step 6 still goes through `mr.py put`.
