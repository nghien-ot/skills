# Component packet template

One packet per scoped visible component, at `design/components/xx_<component_name>.md`. Sections 1–6 and 8, plus the unnumbered `## Assumptions`, `## Open questions`, and `## Rejected candidates`, let an implementer work without reopening the source. Replace every placeholder. Keep the exact section order; start with the variant matrix from `PROCEDURE-1.md`.

```markdown
# Component specification: <component ID and name>

## 0. Document control
- Component ID/name · Status: `DRAFT | EVIDENCE_READY | BOUNDARY_ONLY | BLOCKED: <reason> | EXCLUDED`
- Author / owner / date · Audience (implementer, reviewer, validator)
- Source authority and snapshot (source, version, precedence rule)
- Parity mode: `text-only | capture-assisted | exploratory capture-assisted | N/A`
- Evidence epoch/run

Statement labels: Observed, Required, Inferred, Estimated, Recommended, Open question, Assumption. Material statements link `E-###`, `REQ-###`, `INF-###`, `A-###`, or `Q-###`.

## 1. Scope, status, boundary, viewport, exclusions
- Purpose and the implementation decision this packet enables
- Claimed boundary: the component root and every rendered child
- Boundary type: `component | page`
- In scope: rendered nodes, variants, states, interactions
- Target CSS viewport (exact), and source capture viewport/native dimensions (separate, or N/A with reason)
- Read-only/no-mutation boundary
- Acceptance status by scope

| Parent or adjacent context | Exclusion reason or included boundary | Evidence/Q | Status |
|---|---|---|---|

Explicit exclusions (breakpoint, route/frame, state, host context, mutation), each with reason and status.

## 2. Rendered anatomy and explicit component tree
The actual rendered tree, every design-level boundary, including repeated, optional, conditional, and selected-region composition. Mark primitives `VERIFIED LIBRARY PRIMITIVE` (package, export, version evidence), `CUSTOM`, `PLATFORM`, or `TBD/UNRESOLVED PRIMITIVE` (with `Q-###`).

<tree in a text block>

| Node/path | Boundary kind | Primitive status and evidence | Render role/state | Evidence/Q |
|---|---|---|---|---|

Rendered-state coverage: one row per state (initial, selected, expanded, focus, loading, empty, error, below-fold, and terminal/lifecycle states) with trigger, rendered difference, evidence or `Q-###`. A reachable but unobserved state is `NOT_OBSERVED` with a `Q-###`.

## 3. Props design and ownership (review boundary)
Run the rendered-value completeness gate (SKILL.md) first. Gate record: capture IDs in render order; exemplar IDs; literal sweep with unresolved/`Q` rows; inventory-to-Section-5 mapping; independent reviewer and result.

- Neutral inventory: one row per visible item in render order (literal, relationship, consequence, evidence, unresolved status); no owner or class here.
- Ownership and SSOT: parent/domain values, local transient state, derived projections, genuine shared authority, equal fixture values, unresolved relationships.
- Privacy boundary: PII, URL/asset, fixture, redaction, publication constraints.
- Raw date and SLA inputs: raw ISO-8601 UTC `createdAt` and `slaDeadline`; the component owns parsing, formatting, timezone, nullability, and `remaining`/`Breached` against an injectable clock. Unsupported semantics are `Q-###`.
- Domain-rich review model: neutral domain types and typed collections for established fields, every render-affecting parent field, loading/empty/error inputs only when evidenced or required. Review-model decision check: can the named types render every documented anatomy, variant, and consequence? If not, reject the lossy scaffold and name the missing field.

| Field/path | Type/schema | First-principles role | Class | Owner | Derived display logic | Evidence | Privacy | Open questions/blockers |
|---|---|---|---|---|---|---|---|---|

| State/event/output | Owner or receiver | Initial/default and reset | Trigger/payload | Rendered consequence | Mutation boundary | Evidence/Q | Status |
|---|---|---|---|---|---|---|---|

Smallest-boundary decision: controlled/uncontrolled semantics only when evidenced; rejected candidates and why.

## 4. Visual implementation baseline
Label every value Observed, Required, Inferred, Estimated, or Recommended. Numbers for every visible element: padding, gaps, sizes, font size and weight, colour token, line-height, column width basis (proportional, fixed, or content-driven).
- Render order and hierarchy · Geometry and anchors (alignment of every interactive group) · Typography · Surfaces and treatment · Assets and icons · Content and overflow (literal fixed copy and order, variable template, wrapping, truncation) · State visuals · Fixture/render-equivalence constraint location

| Element/path | Render contract or bounded range | Statement label | Evidence/Q | Status |
|---|---|---|---|---|

## 5. High-level value classification
The one authoritative inventory for the claimed boundary: the component and rendered children only. Classes: exactly `Fixed`, `State`, `Props`.

| Value (verbatim from mockup; list variants when needed) | Class | Owner | Remarks | Blockers |
|---|---|---|---|---|

### Interaction and state matrix
One row per interaction the design shows or implies (click, focus, hover, type, select, remove, open, close, keyboard, outside click). Also conditional visibility, and for tables and lists the column layout, grouping, and each column's width basis.

| ID | Trigger | Designed result | Evidence/Q |
|---|---|---|---|
| INT-### | | | |

### Deviation register
Every intended difference between design source and implementation, with its authority. Write `None.` when empty. An element or interaction with no row is implemented as designed. A stale value deviates only itself. Re-open a deviation when later evidence shows it is broader than recorded; a deviation not re-checked against the authoritative source blocks its boundary.

| Item | Design source value | Implemented value | Basis (spec line or decision ID) |
|---|---|---|---|

## 6. PRD behavior stories
One story per in-scope user-visible behaviour.

| US ID | Story class | Actor | Intent/value | Preconditions | Given | When | Then | Source inputs and owner | State/reset | Mutation boundary | Evidence/Q | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

## Assumptions
Keep the heading even when empty (`None — no assumptions recorded.`). One package-global `A-###` per evidence-backed, low-impact, reversible choice, mirrored once in `design/QUESTIONS.md`.

| A ID | Assumption | Basis/evidence | Affected component/Q IDs | Reversal trigger | Source packet link | Central index link | Authority |
|---|---|---|---|---|---|---|---|
| A-### | | | | | #assumptions | ../QUESTIONS.md#a-### | assumption only; does not authorize implementation, WBS, parity, or acceptance |

## Open questions
Keep the heading even when empty (`None — no genuine open questions recorded.`). One package-global `Q-###` each, mirrored in `design/QUESTIONS.md` (at most 10 genuine questions unless the user asks for more; assumptions do not count). A target-render-affecting question blocks `EVIDENCE_READY`. Escape literal `\|` inside table cells.

| Q ID | Question/conflict | Decision impact | Current evidence/status | Smallest decision/evidence needed | Owner/component | Source packet link | Central index link | Source/superseded Q IDs |
|---|---|---|---|---|---|---|---|---|

### Source-question traceability
Every source `Q-###` appears once and maps to a canonical `Q-###` or `A-###` (`None — no source question IDs.` when none).

| Source Q ID | Canonical Q/A ID | Mapping type/status | Evidence or decision link |
|---|---|---|---|

## Rejected candidates
Its own heading and table, separated from the questions by a blank line.

| Candidate | Proposed role/boundary | Decision | Reason | Evidence/Q | Contract impact |
|---|---|---|---|---|---|

## 8. Sign-off gate and readiness status
- Component status · Technical status · Visual status · Review status · Official acceptance · WBS/production acceptance (each scope-qualified)
- Sign-off checks: scope names the component and its children; the tree precedes Props; display is component-owned with raw ISO-8601 inputs; Section 5 is the single five-column table with exact classes; the rendered-value completeness gate ran and an independent reviewer compared values in render order; the baseline covers order, geometry, typography, surfaces, assets, overflow, states; every behaviour has a story; read-only limits are explicit; no open target-affecting `Q-###`; evidence, fixtures, viewport, hashes, and validation references are complete.

| Gate | Sign-off owner | Date | Result/status | Evidence or decision |
|---|---|---|---|---|

## Appendix: reference-only evidence, fixtures, history
No new decisions here.

| ID | Source/version or render | Route/frame/state | Boundary | Viewport/native dimensions | Hash | Producer/method and epoch | Evidence role | Linked section |
|---|---|---|---|---|---|---|---|---|

| FIX ID | Boundary/state | Fixed-copy reference | Variable template and value | Render-equivalence constraints | Counts/timestamps/timezone/nulls/lengths | Locale/fonts/assets/environment/replay | Digest and evidence |
|---|---|---|---|---|---|---|---|

| Date/version | Change or superseded decision | Reason | Affected IDs/sections | Approver/evidence |
|---|---|---|---|---|
```

## `design/QUESTIONS.md`

The authoritative register of package-global `A-###` and `Q-###`: each canonical ID once, with the metadata above, a link to its packet, and a link back. Packet and index agree; a host plan's recorded user decision for the same item wins, and both update in the same edit. Final validation fails on: adjacent tables without a heading between them; a literal unescaped pipe in a cell; a `Resolved` question whose decision is not written into the affected sections.
