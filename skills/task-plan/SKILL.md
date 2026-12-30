---
name: task-plan
description: Use when a discovered scope needs planning, because implementation needs a spec, risks, and a test plan it can follow without guessing.
disable-model-invocation: true
---

# task-plan

Input: `<task-dir> P<NN>`, a scope row in `discover/SCOPES.md` (a task with no `SCOPES.md` passes `D<NN>` instead and plans that one discovery as its scope). Load the `task-rules` skill, then the skills its Skills by stage table lists for this session first. Your brief carries the task statement and the `G` decisions that bind this plan. You run in the task worktree; commit only the `plan-P<NN>` unit's paths. Use the vocabulary in `<task-rules>/DESIGN.md` throughout. Build no code, branches, or MRs: planning documents only.

## Steps

1. **Read** your scope's row in `discover/SCOPES.md` and every discovery it lists, plus the files and code they cite. The scope row is your whole contract with the rest of the task: plan inside its files, and treat another scope only through the contract its row fixes. Sibling plans stay unread, so nothing in this plan moves when they change. A cited file in another repo stays unreadable until that repo's clone exists, so clone each repo the discovery cites (`task_git.py clone <repo>`, step 2) before you read it. Delegate any further digging, as the budget requires. Done when every claim in the discoveries you will build on has been checked against its cited evidence. A change the scope needs outside its row's files is a `blocking` needs-human item ("scope split"), never a claim about another plan.

2. **Preflight** per [`PREFLIGHT.md`](PREFLIGHT.md): sources, fresh base SHA per repo, repo rules, verified contracts, UI answer, and a runnable test path. Done when `PREFLIGHT.md`'s done criterion holds.

3. **Design the approach.** Lay out up to 3 candidate approaches with their trade-offs, judged on depth, locality, and seam placement. A `Plan` subagent can draft them (see `DELEGATION.md`). Recommend the one that best fits the task statement in your brief, the repo rules, and the recorded decisions. Run the seam inventory in [`BOUNDARIES.md`](BOUNDARIES.md) on the result.

   Answer each of the discoveries' `## Open questions` with a recommendation, and record each as an advisory needs-human item for the plan-gate grill. Treat the recommendation as the working assumption. A choice that hinges on product or risk judgement gets the same treatment. Done when one approach is recommended, every open question has a recommendation, and `BOUNDARIES.md`'s done criterion holds for every repo the plan touches.

4. **Write `plans/P<NN>-<slug>/PLAN.md`** as the lean hub in [`HUB.md`](HUB.md), with appendices beside it (`APPENDIX-<L>-*.md`). For a rendered surface, add the `## UI scope` block per [`UI.md`](UI.md). No human is in this session to confirm the seams, so add them under `## Needs human` as one `blocking` item; the plan-gate grill settles it. Done when every section of `HUB.md` except `## Risks` (step 5) is present or omitted as not applicable, the hub is within its budget, and the file stands alone with its appendices.

5. **Assess risks** in `## Risks`, per [`RISKS.md`](RISKS.md). A residual `high`, or a risk the plan cannot mitigate, is a `blocking` needs-human item; a residual `medium` is an `advisory` one. Each carries your recommendation: accept, mitigate further, or defer. Done when every risk has a mitigation, a proof, and a residual rating, and every residual `medium` or `high` has its needs-human item.

6. **Write `plans/P<NN>-<slug>/SPEC.md`** from the plan, reading [`SPEC-TEMPLATE.md`](SPEC-TEMPLATE.md) at this step. The spec lives only here, in the tracking repo; it is never published to an issue tracker. Done when every user story traces to the discovery, every testing decision names a seam from `PLAN.md`, and every `avoid` or `reduce` mitigation appears as an implementation decision.

7. **Write `plans/P<NN>-<slug>/TEST-PLAN.md`**, the proposal the plan-gate grill confirms: for each acceptance condition and each risk's proof, the scenarios that prove it (errors and edge cases included), with the fields `task-rules`' Test plan section lists. Done when every user story in `SPEC.md` has at least one scenario.

8. **Evaluate the test plan** at the top of `TEST-PLAN.md` under `## Evaluation`, per `RISKS.md`: the coverage matrix, the strength of each scenario, and the gaps. Close each gap with a scenario or record it as a residual risk. Then run `py3 <task-rules>/scripts/verify_plan.py <task-dir> <task-dir>/plans/P<NN>-<slug>`, both paths absolute and run from where you are (a `cd` into the task folder is refused), and fix every finding it prints: it holds the half of the cross-check that is mechanical — citations that resolve, IDs that are defined, the hub's budget, every user story reaching a scenario, and each risk's `Proved by` resolving to a scenario, a monitor, or a rollback step. Commit the plan's files with `task_git.py commit "$TASK_WORKTREE"`. Done when `verify_plan.py` prints `VERIFIED: clean`, `RISKS.md`'s done criterion holds, `UI.md`'s too for a rendered surface, and no contradiction between hub, appendices, spec, and test plan is left open.

End with the session-result block.

## Later rounds

You are the unit's worker for the whole scope: every later round resumes this session with `Round <r>: fix <findings-path>`. Follow `<task-rules>/FIX.md` then, in place of the steps above; the plan is already in your context.
