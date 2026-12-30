# Visual audit

For an implement unit that changes a rendered surface with a design source. `test-change` runs it in step 3, after the pairs are captured, and it decides the UI part of the verdict. Only the audit settles visual fidelity; suites, lint, CI, and code review settle other questions.

## Two audit groups

Run both and report them apart; a pass in one says nothing about the other.

- **Group A, fidelity:** does the build match the design source? Each difference is `registered` (the deviation register lists it) or `unregistered`. This is the pass/fail gate.
- **Group B, design quality:** where the design is silent (an impl-only loading, error, hint, or empty-with-search state, a value the design never shows), is the build good UI on its own terms: coherent, legible, consistent with the rest of the surface? A Group B finding never blocks on fidelity grounds, and it is always recorded and surfaced.

An impl-only element is a Group B question, never a Group A deviation and never an automatic pass. Every finding names its group.

## Viewports

Audit at four fixed viewports. One viewport hides layout that diverges only when the container's relation to the viewport changes (a centred max-width on one side only), and hides responsive collapse entirely.

| Viewport | Represents |
|---|---|
| **1366×768** (primary) | Low-end laptop, full width. All comparison and measurement defaults here. |
| **683×768** | A low-end laptop at half width, beside another window. |
| **1728×1117** | MacBook Pro 16-inch default. |
| **2560×1440** | 2K monitor, the widest realistic case. |

- **Same sizes on both sides.** A live design source renders at whatever viewport you give it, so capture it at the same four sizes; add no separate design viewport.
- **Prototype column:** each state's design capture at the primary viewport is also the Prototype image of that state's before/after table, captured as `EVIDENCE.md` (Before and after) in the `task-rules` skill says.
- **One browser:** design, before, and after images all come from the same `browser.py` browser, pinned to the viewport as `TEST-METHOD.md` in the `task-rules` skill sets it.
- **Sweep scope:** the full state matrix at the primary viewport; at the other three, the default populated view plus every state with a collapse, hide, wrap, or breakpoint behaviour.
- **Pin the viewport before every capture**, then check the saved image's pixel size matches it. An unpinned capture takes the tool's default and silently breaks every width-dependent measurement.
- **A pair whose images differ in size is not evidence.** Its width-dependent measurements are `UNMEASURED`; re-capture the whole pair (never one side) before filing a finding from it, and name any pair still unmatched.
- **A design can clip its own content.** When its tail columns or rows are cut off by its own container, scroll that container and say so; a wider capture will not reveal them.

## Inputs

- `plans/P<NN>-*/design/` (`DESIGN.md`, component specs) and the reference captures in the evidence folder. Auditor prompts cite these paths; they never paraphrase the design.
- The deviation register (an appendix of the plan, per `task-plan/PREFLIGHT.md`) and each component's interaction and state matrix. A difference is acceptable only when the register lists it with a spec line or a `G` decision. An entry covers only the property it names.
- The unit's exact HEAD SHA. Captures from an older SHA are stale.

## Procedure

1. **Capture (one subagent).** For every design state in `DESIGN.md` (default, open, focused, populated, selected, empty, loading, error, limit reached, and the rest), capture the build in the same state at the primary viewport, then run the sweep at the other three. For a lifecycle object, capture its terminal states (resolved, closed, merged, cancelled) on both sides and record which statuses each side renders: a status on one side only is a finding either way, a designed terminal state left unpaired is `MISSING`, and an enum status no row renders is `NOT_OBSERVED`. Save `NN-<state>-<viewport>-design.png` and `NN-<state>-<viewport>-build.png` pairs, plus 2x crops of the in-scope component, into the evidence folder (`evidence.py dir`), and write `INDEX.md` there: each pair, the design source, the build route, the SHA, the viewport, and how the state was reached. Check each design image depicts its named state (the view itself, not a parent view) before pairing, and check every claim in `INDEX.md` about a shot against the saved image, not the live page. A design state the build cannot reach is `MISSING`. A missing build capture is captured or named as a gap; a sibling capture of the same state and scroll position may stand in when `INDEX.md` records the substitution and why. Note whether each side renders in the light DOM or a shadow root, since selectors do not carry across. When the design source is a live page, also save `computed-styles.md`: computed styles and bounding-rect gaps of the in-scope elements in both apps. Done when every design state has a matched-size pair or a `MISSING` entry at the primary viewport and across the sweep.
2. **Audit (one subagent per pair, in parallel, blind).** Each looks at its two images only through `py3 <task-rules>/scripts/look.py` and a `task-image-reader`, asking one measurement per question on the 2x crops, and sees only the matching component spec: no plan rationale, implementer notes, or other auditors' results. It must:
   - list every difference: element present or missing, interaction model, layout and alignment, copy, iconography, spacing, colour, states;
   - measure the crops (padding, gaps, control and row heights, button widths, icon, checkbox and chip sizes, font size and weight) against the spec's values and `computed-styles.md` when present, and report every delta of 2px or more, or any weight change;
   - check its own readings: sample several pixels inside a fill, re-measure any reading another capture contradicts, and give the sample coordinates of a load-bearing value;
   - back each "missing" claim with a positive control: one element the same scan found in the same region;
   - list out-of-scope differences (page chrome, fixture data) in a separate table;
   - run the anomaly checklist below over the whole build image;
   - only then read the deviation register and mark each Group A difference `registered` (cite the entry) or `unregistered`, and judge each undesigned state as Group B.

   Its table (difference, severity `blocker` / `major` / `minor`, group A or B, registered or not) lists every row, minor ones included. Done when every pair has a table.
3. **Interaction pass.** For each interaction in the component spec (click, focus, open, close, type-to-filter, select, remove, keyboard, outside click), perform it in the build and record the observed result beside the designed one in `INDEX.md`. Done when every interaction in every component spec has a recorded result.
4. **Adjudicate.** Read the auditors' tables, not the images.
   - Every `unregistered` Group A difference is a finding `T<round>-<n>` until it is fixed, or approved by the user and added to the register. Group B findings go under `## Notes` of the test file with a proposed disposition, for the reviewer to rule on.
   - Reconcile each blind finding against the design source: a finding the source explains (a design that clips its own container, a value the register already approves) is dropped or reframed, with the reason recorded. Where the written spec is silent, follow the design source.
   - Re-measure any finding that would change a decision and rests on one reading or one auditor. Report a withdrawn finding as `retracted`.
   - Recompute every count from the tables after each edit; never carry a count over from prose.
   - On re-audit, verify a fixed row against its recorded root cause, not only the absence of the symptom. Re-run steps 1–2 for the pairs a fix touched, then once for the whole set at the final SHA.
5. **Report.** Write `AUDIT.md` in the evidence folder: Group A and Group B tables, the interaction results, retractions, and the counts. Put each finding's pair beside it as a ` ```pair ` block (`VIEWS.md`), captioned with the state, viewport, and measured delta, then render it with `<task-rules>/scripts/report_html.py` to `AUDIT.html` and check it with `verify_report.py`: the page embeds every pair, and the raw captures stay on disk. Regenerate the HTML whenever the markdown changes, so the two always agree. Done when both files exist and agree.

Done when every pair is captured at the current SHA at the primary viewport and across the sweep, every auditor table has zero unregistered Group A differences and zero anomalies, every Group B finding has a disposition, `AUDIT.md` and `AUDIT.html` exist and agree, and `implementation/tests/<unit>-T<round>.md` records the pair count, the counts of differences, registered differences, Group B findings, and anomalies, and links both reports. `raise-mr` puts the build pairs in the MR description. Any other result is `fail`.

## Anomaly checklist

Every auditor checks the whole build image for:

- stray or duplicated elements: bullets, separators, empty wrappers, double borders, leftover debug text;
- raw identifiers shown to users: UUIDs, database IDs, enum keys, `null`, `undefined`, `N/A` where the design shows a value, untranslated keys;
- placeholder or lorem text, default component labels, wrong or missing required markers;
- popups, menus, tooltips, or dropdowns clipped, mispositioned, outside their container, or behind other layers;
- text truncated, overflowing, or wrapped where the design shows one line;
- misaligned controls: footer buttons, icon and label pairs, header actions, close buttons on the wrong side;
- a wrong component variant: bordered card vs plain row, primary vs secondary button, input vs static label;
- missing states: no loading, empty, error, or disabled styling where the design has one;
- inconsistent copy: casing, punctuation, counts or limits that disagree with the code or the spec;
- browser default styling leaking through: focus outlines, list bullets, link underlines;
- spacing and typography drift of 2px or more, or one weight step;
- an impl-only state or value with no design counterpart (error banner, validation hint, extra action, extra lifecycle status), listed for a Group B judgement;
- layout that diverges only at some viewports: centring, max-width, or a collapse breakpoint that differs between the sides;
- the build contradicting itself: two values for one token on the same page (two greens, two divider greys);
- a different default: the sides opening on a different tab, filter, sort, or view.

Add an item whenever an audit or a user review finds an anomaly class this list missed.
