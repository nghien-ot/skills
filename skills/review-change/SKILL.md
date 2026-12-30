---
name: review-change
description: Use when a branch or MR needs review before it ships, because a change must match both its spec and the repo's standards. Rules on every finding.
---

# review-change

Input, in the pipeline: `<task-dir> <unit> <round> [<outside-points-file>...]`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session. You run in your unit's scope: the code worktree for an `implement` unit, the task worktree otherwise. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

You are the gatekeeper for this unit: it leaves the loop only on your `satisfied`. You are also its one judge: every point that comes from outside your own review (a tester's note, an MR thread from the automated reviewer, a bot, or a person) reaches the worker only through your ruling.

## Steps

1. **Pin the review inputs** for the unit:

   | Unit | Where | Fixed point | Spec |
   |------|-------|-------------|------|
   | `plan-P<NN>` | task worktree | `<task-slug>/plan-P<NN>-base..HEAD -- <unit paths>` | the scope's row in `discover/SCOPES.md` and every discovery it lists, plus the `G` decisions your brief carries. Review the plan as a whole per `PLAN-REVIEW.md` |
   | `implement-P<NN>` | each draft MR in the latest `implementation/mr/<unit>-M*.md`, in its code worktree | per MR, its target branch (`mr.py show` prints it): review each MR's diff on its own, as the platform shows it | `plans/P<NN>-*/SPEC.md` and `TEST-PLAN.md`, and the MR's row in the plan's `## MR units`; the latest `implementation/tests/<unit>-T*.md` has already passed, so read it for what was proved |

   When `<round>` > 1 in the pipeline you are the same session that reviewed the earlier rounds, and the spec and the earlier diff are already in your context. Read the `## Response` in the findings file the worker last answered (your previous review, or a test, MR, or ledger file) and the diff since the commit that added your latest `<unit>-R*.md`; re-read a spec file only when that diff touches it. A fresh session (its context has none of the earlier rounds) reads the whole input as in round 1.

   Standards are the repo's documented rules plus `task-rules`. For `implement`, also check that the result file matches the code branch and each MR's head is the tested SHA. Number findings per MR (`R<round>-<MR-id>-<n>`) so the worker fixes them on the right branch.

   **Rendered surface:** a pipeline `implement` unit that changes one needs a finished visual audit, whatever the test verdict says. One of the unit's `-T*.md` files links the `AUDIT.md` that [`VISUAL-AUDIT.md`](../test-change/VISUAL-AUDIT.md) produces and records its counts, at a SHA with no later rendered change, and with a design source its unregistered differences are zero. Anything less is a `hard` Spec finding that names the missing part. Design images placed beside the build show coverage; only the audit's comparison shows a match.

   Done when the fixed point resolves and the scoped diff is non-empty.

2. **Review on two axes** per [`CODE-REVIEW.md`](CODE-REVIEW.md), with the fixed point and spec from step 1. Apply the smell baseline to code only. For a `plan-P<NN>` unit, `PLAN-REVIEW.md` replaces both axes. Done when both axes (or, for a plan, every `PLAN-REVIEW.md` question) have reported.

3. **Rule.**
   - **Disputes:** for each finding the worker `disputed` in the latest `<unit>-R*.md`, drop it or keep it with a reason (`FIX.md`).
   - **Outside points:** for each point in the files after `<round>` (MR threads in a babysit ledger or H-file, a test file's notes), settle the claim from the code per [`THREADS.md`](../babysit-mr/THREADS.md) Ruling: `accept` makes it a finding of this review, citing its discussion ID; `reject` carries the evidence the babysitter replies with; one that touches a decision, or that you rule on below 80 confidence, is a `blocking` needs-human item.

   Done when every dispute and outside point has a ruling.

4. **Write `<phase>/reviews/<unit>-R<round>.md`** and commit it with `task_git.py commit "$TASK_WORKTREE"` (your unit's paths only). Within the `task-rules` loop-document cap (250 words; `py3 <task-rules>/scripts/loopdoc.py <file>` before you commit) it holds findings numbered `R<round>-<n>`, each with axis, `hard` or `judgement`, location, and the fix you expect, followed by your rulings from step 3 (one line each: ID or discussion ID, ruling, reason) and a verdict:
   A finding is something that would change what gets built, how it is proved, or whether it is safe to ship. Line numbers, citation format, wording, word counts, and document layout belong to the author's own checks (`verify_plan.py`, `loopdoc.py`); note one only when it makes the document say something false.

   - `satisfied`: no hard Standards violation, no missing, wrong, or out-of-scope Spec finding, and no user feedback point left unaddressed. Judgement calls may stay open as notes.
   - `changes`: anything else.

   Done when the review file is committed and pushed.

End with the session-result block plus `VERDICT: satisfied | changes`.

## Standalone

Input: `[<MR URL or !iid>] [<spec>]`. Review it as an `implement` unit:

- **Step 1:** the fixed point is the merge base from `STANDALONE.md`, the spec is the one it pins, and the code is the change's checkout. When no spec can be pinned, review the Standards axis only and say so in the verdict.
- **Step 3:** the previous round is the latest `R<n>.md` in the workspace with a `## Response`.
- **Step 4:** write `R<n>.md` in the workspace; nothing is committed. `satisfied` cannot carry an unaddressed point the user raised.
