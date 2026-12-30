# Risks and test-plan evaluation

Two tables in one plan unit, written by `task-plan`: the risk register in `PLAN.md` (`## Risks`) and the evaluation at the top of `TEST-PLAN.md`. Each is a table, one fact per cell. Ratings are `low`, `medium`, or `high`, and each carries its reason.

## Risk register (`PLAN.md`, `## Risks`)

Find risks by walking the chosen approach, not by brainstorming: each changed module, each seam, each dependency on another plan, the rollout, the data, and each security finding in the discovery. Also add the risk of the change failing to fix the issue. For an action made of several writes, ask at each point between two writes what is already saved, what the user is told, and what a second attempt does, both from the same screen and after closing, reopening, or leaving it. For an action whose reply can be slow, ask what a late success and a late failure each do to the screen the user is on by then, including the same screen for another record with unsaved input, and which earlier message is still showing when a retry finishes. For a form, compare every combination of filled and empty fields the screen lets the user send with what the server's validation accepts; when the form reuses part of another screen, carry over that screen's checks too.

| ID | Risk | Likelihood | Impact | Early signal | Mitigation | Kind | Proved by | Residual | Status |
|----|------|------------|--------|--------------|------------|------|-----------|----------|--------|
| RK1 | what could go wrong, as a mechanism | rating + reason | rating + reason | the metric, log, or test that shows it first | the action, with its owner | avoid / reduce / detect / recover | a scenario named in `TEST-PLAN.md`, a monitor, or a rollback step | rating after mitigation | open / mitigated / accepted |

Mitigation kinds:
- **avoid:** change the design so the risk cannot happen.
- **reduce:** guard it (flag, validation, smaller blast radius, stacked rollout).
- **detect:** an alert, monitor, or readback that shows it within minutes (`observability` for monitors).
- **recover:** a rollback or repair step that was rehearsed or is mechanically safe.

The register holds all rows in the hub up to 5; beyond that the full register moves to an appendix and the hub keeps the top three with ID, risk, likelihood, impact, mitigation, and residual. A risk that needs the user cites its `DEC<n>`.

A mitigation is real when it lands in `PLAN.md` changes, a `SPEC.md` decision, a `TEST-PLAN.md` scenario, a monitor, or a rollback step; "be careful" is not one.

## Test-plan evaluation (`TEST-PLAN.md`, `## Evaluation`)

Judge the proposal as a reviewer would, before the grill sees it.

1. **Coverage matrix:** rows are acceptance conditions and risks, columns are scenarios. Every row has at least one scenario, or a `not testable` entry with the reason and the mitigation that stands in.
2. **Scenario strength**, one row per scenario:

   | Scenario | Proves | Catches | Misses | Positive control | Before state reproducible | Level |
   |----------|--------|---------|--------|------------------|---------------------------|-------|

   A scenario that cannot fail on the base commit proves nothing; fix it or drop it.
3. **Gaps:** each row with no scenario, each `Misses` that matters, and each risk whose only cover is `detect` or `recover`. A gap becomes a new scenario, or a residual risk with `Status: accepted` awaiting the grill.

Done when every acceptance condition, and every risk rated `high` in either column, has a scenario or a `not testable` entry, each `Proved by` resolves to a real scenario ID, monitor, or rollback step, and each gap is closed or recorded.
