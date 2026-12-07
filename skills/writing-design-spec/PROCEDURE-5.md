# Phase 5 — Write `design/DESIGN.md`

Detail for step 5 in `SKILL.md`; shared rules in `PROCEDURE-SHARED.md`.

## Draft the specification

- **Component packets** follow `COMPONENT-TEMPLATE.md` in its order, with the variant matrix first.
- **Page specs** follow [`PAGE-SPEC-TEMPLATE.md`](PAGE-SPEC-TEMPLATE.md).
- Interaction table, one row per trigger: `Component/page ID | INT ID | Trigger/modality | Preconditions | Baseline E ID(s) | Result E ID(s) | Delta | Positive-control E ID | Reachability | Mutation boundary | Persisted/server effect | Loading/disabled/error behavior | Evidence`.
- Questions table: `ID | Question or conflict | Impact | Owner | Needed by | Evidence | Decision/status`.
- Fixtures (`FIX-###`) hold exact copy and order, templates, values, constraints, counts, timestamps and timezone, nulls, conditional regions, and content lengths, as synthetic data, and prove no API ownership. An `EVIDENCE_READY` fixture also records version or digest, locale, fonts, assets, browser environment, and replay command. `BOUNDARY_ONLY`, `BLOCKED`, and `EXCLUDED` rows state `Fixture: N/A — not an implementation promise`.
- Traceability: a requirement-to-page, component, state, and evidence matrix; screenshot coverage and omitted regions; a conflict log; confidence notes. Every material requirement maps to an `E-###`.
- Tokens, typography, colour, spacing: label each value exact, estimated, recommended, or unspecified; invent no token values. Responsive: only sourced breakpoints. Analytics: `Not specified` without evidence.
- The engineer checklist (viewport, route, state, copy, templates, fixture, geometry, typography, surfaces, icons, wrapping, anatomy, in-scope behaviour) stands apart from any WBS. WBS exists only after approval: stable IDs (new ones added, never renumbered), dependencies, observable acceptance criteria, owner and status; `BOUNDARY_ONLY`, `BLOCKED`, and `EXCLUDED` portions never appear.
- Delete or archive no superseded file without authorization; link or mark the supersession.
