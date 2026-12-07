# Visual audit

For an implement unit that changes a rendered surface with a design source. `test-change` runs it in step 3, after the pairs are captured, and it decides the UI part of the verdict. Only the audit settles visual fidelity; suites, lint, CI, and code review settle other questions.

## Inputs

- `plans/P<NN>-*/design/` (`DESIGN.md`, component specs) and the reference captures in the evidence folder. Auditor prompts cite these paths; they never paraphrase the design.
- The deviation register (an appendix of the plan, per `task-plan/PREFLIGHT.md`) and each component's interaction and state matrix. A difference is acceptable only when the register lists it with a spec line or a `G` decision.
- The unit's exact HEAD SHA. Captures from an older SHA are stale.

## Procedure

1. **Capture (one subagent).** For every design state in `DESIGN.md` (default, open, focused, populated, selected, empty, loading, error, limit reached, and the rest), capture the build in the same state at the design's viewport; for a lifecycle object, its terminal states too. Save `NN-<state>-design.png` and `NN-<state>-build.png` pairs, plus 2x crops of the in-scope component, into the evidence folder (`evidence.py dir`), and write `INDEX.md` there: each pair, the design source, the build route, the SHA, and how the state was reached. Check each design image depicts its named state before pairing. Check every claim in `INDEX.md` about what a shot shows against the saved image, not the live page. Record a design state the build cannot reach as `MISSING`. When the design source is a live page, also save a computed-style table of the in-scope elements in both apps. Done when every design state has a pair or a `MISSING` entry.
2. **Audit (one subagent per pair, in parallel, blind).** Each looks at its two images only through a `task-image-reader` subagent (`look.py` prints the prompt), asking one measurement per question on the 2x crops, and sees only the matching component spec: no plan rationale, implementer notes, or other auditors' results. It must:
   - list every difference: element present or missing, interaction model, layout and alignment, copy, iconography, spacing, colour, states;
   - measure the crops (padding, gaps, control and row heights, button widths, icon, checkbox and chip sizes, font size and weight) and report every delta of 2px or more, or any weight change;
   - list out-of-scope differences (page chrome, fixture data) in a separate table;
   - run the anomaly checklist below over the whole build image;
   - only then read the deviation register and mark each difference `registered` (cite the entry) or `unregistered`.

   Its table (difference, severity `blocker` / `major` / `minor`, registered or not) lists every row, minor ones included, and leaves the judgement of whether a difference is fine to the adjudicator. Done when every pair has a table.
3. **Interaction pass.** For each interaction in the component spec (click, focus, open, close, type-to-filter, select, remove, keyboard, outside click), perform it in the build and record the observed result beside the designed one in `INDEX.md`. Done when every interaction in every component spec has a recorded result.
4. **Adjudicate.** Read the auditors' tables, not the images. Every `unregistered` difference is a finding `T<round>-<n>` until it is fixed, or approved by the user and added to the register. Where the written spec is silent, follow the design source. On re-audit, verify a fixed row against its recorded root cause, not only the absence of the symptom. Re-run steps 1–2 for the pairs a fix touched, then once for the whole set at the final SHA.

Done when every pair is captured at the current SHA, every auditor table has zero unregistered differences and zero anomalies, and `implementation/tests/<unit>-T<round>.md` records the pair count and the counts of differences, registered differences, and anomalies. Any other result is `fail`.

## Anomaly checklist

Every auditor checks the whole build image for:

- stray or duplicated elements: bullets, separators, empty wrappers, double borders, leftover debug text;
- raw identifiers shown to users: UUIDs, database IDs, enum keys, `null`, `undefined`, untranslated keys;
- placeholder or lorem text, default component labels, wrong or missing required markers;
- popups, menus, tooltips, or dropdowns clipped, mispositioned, outside their container, or behind other layers;
- text truncated, overflowing, or wrapped where the design shows one line;
- misaligned controls: footer buttons, icon and label pairs, header actions, close buttons on the wrong side;
- a wrong component variant: bordered card vs plain row, primary vs secondary button, input vs static label;
- missing states: no loading, empty, error, or disabled styling where the design has one;
- inconsistent copy: casing, punctuation, counts or limits that disagree with the code or the spec;
- browser default styling leaking through: focus outlines, list bullets, link underlines;
- spacing and typography drift of 2px or more, or one weight step.

