# Phase reports

Read when writing a phase `REPORT.md` (`task-phase`, Finish).

A later phase works from this report plus its own stage inputs (plan adds the discoveries; implement adds `SPEC.md` and `TEST-PLAN.md`). The report is a **map with evidence**: tables and diagrams carry every fact the next phase needs, each with a pointer to its source, and the unit files keep the derivation. When the repo has its own report guideline, that guideline adds to this one.

## Layers

1. **Overview (first screen):** header line, **Verdict** (3–5 bullets, each with a number), **Numbers** (tiles), and one diagram of the whole subject when it has structure or flow. No paragraph.
2. **Tables:** the units table and the phase's main table (below). One row per unit or finding; one fact per cell.
3. **Unit details, collapsed:** one `### <plain-words name>` block per unit, rendered closed (`task-rules`, Pointing the user). Tables inside, no paragraphs.
4. **Short tail:** discrepancies, not covered, review trail, assumptions, needs human, pointers. Each a table or at most five bullets.

## Writing rules

- Convert by content type. Prose only where nothing below fits.

  | Content | Render as |
  |---------|-----------|
  | Parallel items (units, findings, options, repos) | table, identical columns |
  | Flow, dependency, architecture, coverage | Mermaid diagram (load `mermaid-diagram`; subagents get its `SKILL.md` by path) |
  | Timeline of events | Mermaid `timeline` or `gantt`, or a dated table |
  | Key counts and rates | `tiles` block |
  | Status, severity, verdict | chip: a table cell holding only the word |
  | Reasoning, trade-off | a reason / consequence table |
  | Derivation | a link to the unit file, never a retelling |

- **A cell holds one fact**: the mechanism or number with its window and base. "12,345 views carry `code=` in `view.referrer` (30 d, prod)", not "codes leak widely".
- **Plain words:** every heading, cell, and tile reads per rule 11 of the `adhd` skill: everyday words, short sentences, what it means for the user, no unexplained internal names.
- **Prose budget**, measured on the rendered page by `verify_report.py`: prose at most 40% of visible words, median paragraph at most 30 words, no paragraph over 60 outside `<details>`, at most 3 paragraphs in a row. A fact that must stay is moved into a table row.
- Evidence is a pointer: `path:line@sha`, a query string, a unit-file link. Every current-state fact names its base: `repo@sha`, or the live system and query time.
- Keep **done**, **running**, **pending**, **blocked**, **unverified** distinct. Label an inference `inference:` once instead of hedging clauses. A weak negative counts only with its positive control.
- Captions are one line. A diagram that needs a paragraph is redrawn.

## Structure

1. **Header:** `# <task>: <phase> report`, then one line: the bases (`repo@sha`, live systems with query time) and the run history.
2. **Verdict:** the answer, the biggest surprise, what changed against the input.
3. **Numbers:** a `tiles` block, 3–6 lines `value | label`.
4. **Overview diagram:** optional, one.
5. **Units:** columns `Unit | Key finding (with a number) | Status`, where `Unit` is the unit's plain-words name linking to its unit file, then the phase columns below, then process columns (rounds, verdict).
6. **Unit details:** per unit, in this order, each part omitted when empty:
   - `Fact | Evidence` table: the 2–5 load-bearing facts;
   - `Tried | Why dropped` table: failed queries, false negatives, retractions, abandoned approaches;
   - `inference:` bullets; open questions copied from the unit file; `Depends on:` IDs.
7. **Discrepancies:** `Input said | Found | Reconciled` table.
8. **Not covered or unverified:** `Item | Why | Closes with` table.
9. **Review trail:** `Round | Finding that changed a conclusion | Residual accepted`.
10. **Working assumptions:** `Assumption | Needs-human item it waits on`.
11. **Needs human:** the standard line from `task-rules`.
12. **Pointers:** logs, handoffs, result files, and what the next phase reads first.

## By phase

Add these to the units table and tail:

| Phase | Main table columns | Also |
|-------|--------------------|------|
| Discover | input claim, live finding, severity before / after | gaps beyond the input; coverage table: sweep, searched, left out |
| Plan | approach, rejected alternatives with reason, discovery IDs, files / seams, `TEST-PLAN.md` scenarios, `G` decisions, top risks (Likelihood / Impact chips, mitigation kind, residual) | implementation order with reason; coverage matrix discoveries × plans, uncovered discoveries flagged; risk register rolled up across plans (ID, risk, residual, status); test-plan evaluation gaps, each closed or accepted |
| Implement | files and commits, deviations from `SPEC.md` with reason, abandoned approaches, scenario results with evidence pointer, MR URL, pipeline, open threads, follow-ups | dependency diagram of the specs |

## Producing it

1. Fan out per `DELEGATION.md`: one subagent per batch of 5–8 units fills each unit's detail tables from its unit file, reviews, coverage, and logs, copying numbers, windows, IDs, and queries exactly. Every batch returns the same table shape. Then write the Verdict, Numbers, diagram, and tail yourself.
2. Render with `py3 <task-rules>/scripts/report_html.py <phase>/REPORT.md`. The report is a view ([`VIEWS.md`](VIEWS.md)): the units table becomes the ticket rail, unit blocks collapse, status and severity words become stamps, `tiles` become the numbers strip, and an `evidence` block puts the Verdict's pointers in the margin. Never write the HTML by hand. Every Mermaid block renders as an inline diagram (through `mmdc`, or `npx` on a local Chrome-family browser); a block left as source fails the check, so fix its syntax per `mermaid-diagram` and re-render.
3. Check with `py3 <task-rules>/scripts/verify_report.py <phase>/REPORT.html`.

Done when:
- the first screen holds Verdict and Numbers;
- every unit has its detail block;
- every number in the Verdict appears in a unit block;
- every open question and review retraction from the units appears in the report;
- `verify_report.py` prints `VERIFIED: clean` and its `PROSE:` line is inside the budget; quote that line in the session result.
