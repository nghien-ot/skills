# Plan-gate grill

## How to grill

Interview the user relentlessly until you reach a shared understanding. Map it as a **design tree**: every decision branches into the decisions that hang off it.

Work in **rounds**. The **frontier** is every decision whose prerequisites are already settled. Each round, ask the whole frontier at once. Number each question and give your recommended answer, worded so that "yes" accepts it:

```
❓ **Q1** - **<title>**: <question, with the options when there are some>

➡️ <recommended answer>

---
```

Put the same round on a view as well, `<task-dir>/views/grill-R<n>.md` (`VIEWS.md` in `task-rules`). Give it one `options Q<n>` block per question that has options, with your recommendation marked `recommended`. Give it one `gate` block with the reply `round done`, requiring every key. Serve it, post the round through `hitl` (one field per question with options, key `Q<n>`, the recommendation marked, the evidence each question rests on), start both waits, and give the URL under the questions. Then wait for the answers: from the page, your chat channel, or typed, all count the same. Settled decisions push the frontier outward, so recompute it and ask the next round. A question that depends on another question still open in this round belongs to a later round.

Facts are your job, never the user's. Send a subagent for anything the code, reports, or tools can answer. Only the questions downstream of a pending lookup wait for it; ask the rest now. Decisions are the user's: put each one to them.

The grill is done when the frontier is empty, with every branch visited and nothing silently assumed, and the user confirms you share an understanding. Don't act on it before then.

## Topics

These are the root branches of the design tree at the plan gate, alongside the needs-human items and every discovery's open questions. Discover only mapped the issues, so this gate is where the requirement gets decided and the testing gets agreed.

### The requirement

For the task as a whole, and for each discovery `D<NN>` and its plan `P<NN>`:

- **Outcome:** what the user, operator, or system should experience once this is done. Ask about observable behaviour, not the implementation.
- **Acceptance:** concrete conditions under which the user would call it done, written so a test can check them.
- **Scope:** what is in and what is explicitly out. For each discovery: fix it in this task, merge it with another, split it, defer it, or drop it.
- **Priority and order:** which items matter most, and which must land first.
- **Security:** for each security finding, whether to fix it here, track it separately, or accept the risk, and who needs to know.
- **Constraints:** compatibility, rollout, feature flags, data migration, deadlines, and owners outside the team.
- **Approach:** confirm or change the plan's chosen approach and its proposed test seams.
- **Risk appetite:** for each risk in a plan's `## Risks` with a residual of `medium` or `high`, or a `blocking` risk item: accept it, mitigate it further, or defer it, with the cost of its mitigation.

Done when every discovery has a settled outcome, acceptance criteria, and scope.

### How the user wants it tested

For each plan in scope, inside the agreed `Test method` decision (a change to the method itself goes through `TEST-METHOD.md` again):

- **Scenarios:** the scenarios that prove each acceptance condition, including the error, empty, and edge cases the user cares about.
- **Before state:** how to reproduce the problem, or show the feature missing, on the base commit, with the data and steps.
- **Evidence form:** the evidence for each scenario: screenshots, a video of the interaction, `curl` with a DB readback, CLI output, or migration readbacks. Also the viewports, routes, and clients.
- **Environment and data:** local only, or staging too; the seed data or fixtures; accounts and feature-flag states.
- **Test levels:** which behaviours need unit, medium (UAT or integration), or end-to-end coverage, and at which seams.
- **Gaps:** each gap in a plan's `TEST-PLAN.md` `## Evaluation`: add a scenario, or accept the residual risk.
- **Sign-off:** anything the user wants to check personally before the MR goes to human review.

Done when every plan in scope has a scenario list, and each scenario has a before state and an evidence form.
