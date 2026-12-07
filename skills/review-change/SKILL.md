---
name: review-change
description: Change review on two axes, its spec and the repo standards. Use to review the current branch or an MR before it ships, or for a task-pipeline unit's review round.
---

# review-change

Input, in the pipeline: `<task-dir> <unit> <round> <handoff-path>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session, then read the handoff. You run in your unit's scope (`SPAWNING.md`): the code worktree for an `implement` unit, the task worktree otherwise. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

You are the gatekeeper for this unit: it leaves the loop only on your `satisfied`.

## Steps

1. **Pin the review inputs** for the unit:

   | Unit | Where | Fixed point | Spec |
   |------|-------|-------------|------|
   | `discover` | task worktree | `<task-slug>/discover-base..HEAD -- <unit paths>` | the task statement and the `## Feedback` section in your brief. Judge completeness against `discover/COVERAGE.md`. Count as Spec findings: a missed area, a claim without evidence, and a discovery that prescribes a fix instead of mapping the issue |
   | `plan-P<NN>` | task worktree | `<task-slug>/plan-P<NN>-base..HEAD -- <unit paths>` | `discover/D<NN>-*.md`, plus the `G` decisions your brief carries (each one reflected in `PLAN.md`, `SPEC.md`, or `TEST-PLAN.md`). Count as Spec findings what `PLAN-REVIEW.md` lists |
   | `implement-P<NN>` | each code worktree named in `implementation/P<NN>-*.md` | the base commit recorded in the result file | `plans/P<NN>-*/SPEC.md` and `TEST-PLAN.md` |

   Standards are the repo's documented rules plus `task-rules`. For `implement`, also check that the result file matches the code branch. Done when the fixed point resolves and the scoped diff is non-empty.

2. **Review on two axes** per [`CODE-REVIEW.md`](CODE-REVIEW.md), with the fixed point and spec from step 1. Apply the smell baseline to code only. For a `plan-P<NN>` unit, run `<task-rules>/scripts/verify_plan.py <task-dir> <task-dir>/plans/P<NN>-<slug>`: the plan's author ran it at the end of its own work, so a finding here means the author did not, and that is a Standards finding in its own right. Carry any finding into the Standards axis, and spend your own judgement on what a script cannot see — a claim that is false rather than mis-cited, a risk with no mitigation, a scenario that does not exercise its acceptance condition. Done when both the Standards and the Spec axis have reported.

3. **Rule on the previous round** when `<round>` > 1. For each finding the receiver rejected in `<phase>/reviews/<unit>-R<round-1>.md`, either accept the rejection or keep the finding with a reason. Done when every rejected finding has a ruling.

4. **Write `<phase>/reviews/<unit>-R<round>.md`** and commit it with `task_git.py commit "$TASK_WORKTREE"` (your unit's paths only). Within the `task-rules` loop-document cap it holds findings numbered `R<round>-<n>`, each with axis, `hard` or `judgement`, location, and the fix you expect, followed by your rulings from step 3 and a verdict:
   - `satisfied`: no hard Standards violation, no missing, wrong, or out-of-scope Spec finding, and no user feedback point left unaddressed. Judgement calls may stay open as notes.
   - `changes`: anything else.

   Done when the review file is committed and pushed.

End with the session-result block plus `VERDICT: satisfied | changes`.

## Standalone

Input: `[<MR URL or !iid>] [<spec>]`. Review it as an `implement` unit:

- **Step 1:** the fixed point is the merge base from `STANDALONE.md`, the spec is the one it pins, and the code is the change's checkout. When no spec can be pinned, review the Standards axis only and say so in the verdict.
- **Step 3:** the previous round is the latest `R<n>.md` in the workspace with a `## Response`.
- **Step 4:** write `R<n>.md` in the workspace; nothing is committed. `satisfied` cannot carry an unaddressed point the user raised.
