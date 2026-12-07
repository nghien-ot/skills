# PLAN.md hub

`PLAN.md` is the one document the user reads to approve direction. It stays lean; detail lives in appendices next to it. A plan is one spec with one MR unit per repo it touches (see [`BOUNDARIES.md`](BOUNDARIES.md)).

## Shape

- The file title is `#`; sections are `##`, so `## Needs human` and `## Risks` match the headings the rest of the pipeline reads. Budget: about 150 lines, diagrams and tables included. A section that does not apply is omitted. Past the budget, move detail into an appendix and link it.
- Most decision-relevant content first; topology, appendix index, and references last. Sections, in order:
  1. `## Executive summary`: recommendation, scope, blockers, and the outcome you need from the grill. Name every 🔴 ID here.
  2. `## Decisions needed`: table below.
  3. `## Problem statement`, `## Goal`, `## Non-goals`.
  4. `## Approach`: the chosen approach and why, each rejected approach in one line.
  5. `## Target architecture`: changes per repo and module; a diagram where a flow or dependency needs one.
  6. `## Test seams`: each with what it catches and what it misses.
  7. `## MR units`: one row per repo, with its seam inventory and file estimate; `## Follow-up units` when `BOUNDARIES.md` finds more units within a repo.
  8. `## UI scope`: only for a rendered surface, per [`UI.md`](UI.md).
  9. `## Risks`: per [`RISKS.md`](RISKS.md).
  10. `## Rollout and rollback`, `## Depends on` (plan ID plus one line each), `## Tried and ruled out`.
  11. `## Needs human`, `## Appendix index`, `## References` (table: source, how it informs the plan; normative or reference-only).

## IDs

One scheme, so nothing collides with discovery (`D<NN>`) and plan (`P<NN>`) IDs:

| Kind | ID | Note |
|------|----|------|
| Decision | `DEC<n>` | the needs-human item's ID; a 🟢 row cites the `G-<n>` that decided it |
| Risk | `RK<n>` | a risk that needs the user cites its `DEC<n>` |
| Design question | `Q-###` | each one that affects direction is surfaced as a `DEC<n>` row citing it |

## Decisions needed

A table of 3–5 decision groups, split when a row would mix statuses. Define the legend just before it:

| Marker | Meaning | Where it lives |
|--------|---------|----------------|
| 🟢 | decided by the user | the `G-<n>` decision in `TASK.md` |
| 🟡 | working assumption (reversible) | an `advisory` needs-human item |
| 🔴 | ambiguous, needs the user | a `blocking` needs-human item |

Columns: `ID` (marker first), `Decision`, `Recommended`, `Consequence`, `Context`. The `## Needs human` lines are the single source for 🟡 and 🔴 rows, and `TASK.md` for 🟢 rows; the table renders them and never restates them. Each 🟡 and 🔴 row ends with a link `[Context](APPENDIX-<L>-DECISIONS.md#dec3)` to a short `### DEC3` heading: what the code does today, why the decision arises, and what each answer costs. A decision with several options or unverified premises gets its own `APPENDIX-<L>-DEC<n>-<slug>.md`.

## Appendices

Working memory of the plan: API probes, current-state findings, repo constraints, field mappings, the runbook, the deviation register, the full risk register. Each starts with `# APPENDIX <L>: <topic>` and `Relevant specs: <P-IDs>`. Rewrite, split, or delete one when new evidence supersedes it, and keep the appendix index current. Retain evidence redacted: synthetic or truncated identifiers instead of real user data. Surface unresolved design questions in the hub.
