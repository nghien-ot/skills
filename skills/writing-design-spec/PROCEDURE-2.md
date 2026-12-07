# Phase 2 — Map a lean tree

Detail for step 2 in `SKILL.md`; shared rules in `PROCEDURE-SHARED.md`.

## Inspect structure and visuals

- Map pages, flows, frames, routes, shared components, and states; inspect each at the exact viewport; compare the render with extracted metadata and text.
- Link one scoped positive-control `E-###` per route, frame, and state before interpreting any comparison. Pair pixel metrics with human review; MAE alone never accepts layout or spacing.
- Record exact labels, order, hierarchy, geometry, alignment, and spacing at native size and magnified.
- Icons from a component library: record package, version, import path, export name, and size and colour API, and verify the rendered silhouette. An uncertain identity is an open question with a safe fallback, which becomes a `Trial prescription` once approved.
- Classify each number as `Measured`, `Trial prescription`, or `Open question`; any open question blocks `EVIDENCE_READY`. Unresolved font, colour, radius, border, shadow, icon, inner geometry, fixed copy, variable mapping, width or wrapping, or a visible control or state yields `BOUNDARY_ONLY`.
- Normalise only isolated off-grid spacing, to the nearest token, recording observed and normalised values; borders, typography, icon sizes, and user-required values stay exact. Prefer utilities and tokens to raw CSS, and verify a wrapper's real declarations before prescribing overrides.
- Fixed copy: record exact strings, the line-end transcript, the available width, and the right boundary. If wrapping differs, test width, font family, weight, size, line-height, and letter spacing, in that order, and never change copy to force a match. Fixed copy that conflicts with behaviour stays verbatim as reference while the correct implementation copy is specified separately, with the precedence logged.
- Per-element visual contract (required for `EVIDENCE_READY`): semantic role, content variation, fixed strings and order, variable template with fixture value and constraints, substring typography and colour, geometry and anchors, spacing, surface, border, radius, elevation, icon export, size, colour, overflow, state behaviour. Groups (icon + text, badge, tag, button, tab, metadata) also record outer bounds, all-side insets, icon slot and ink footprint, gap, line box and baseline, fill, border, radius, and overflow.
- Anatomy-first gate: map each region to its copy or template, nested anatomy, input or derived value, control role, destination or inert boundary, and fixture value. An unresolved mapping is a `Q-###` that blocks `EVIDENCE_READY`, `VAL-###`, and WBS.
- Source-versus-contract gate before any blind trial: compare every prescribed value with the source, label intentional differences "accepted approximation" with a rationale, correct accidental contradictions, then run an independent holdout comparison.
- Platform or design-system (Duxton) claims need installed-package or authoritative evidence; otherwise `BLOCKED: PLATFORM_CONTEXT_MISSING`, or a platform-neutral contract that excludes platform mapping.
- Every visible element maps to an evidence ID and a contract, or is `EXCLUDED` with a reason; an unmapped element blocks its boundary.
- Do not guess breakpoints, timing, roles, or hidden behaviour. For a large design file, read only the scoped nodes; use `mermaid-diagram` for diagrams.
