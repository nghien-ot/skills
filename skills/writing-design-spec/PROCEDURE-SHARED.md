# Procedure — shared rules

Shared by every phase. Per-phase detail: the file named at each workflow step in `SKILL.md`.

## Modes

Each component packet declares one mode (or `N/A` when `BLOCKED` or `EXCLUDED`):

| Mode | Implementer receives | Allowed status |
|------|----------------------|----------------|
| `text-only` | structured prose and `FIX-###` fixtures, no source visual; every target-render-affecting value exact or tolerated | up to `EVIDENCE_READY` |
| `capture-assisted` | the above plus named sanitized crops, each with path, dimensions, hash, state, and target viewport; a full frame alone is insufficient | up to `EVIDENCE_READY` |
| `exploratory capture-assisted` | a crop and a synthetic recipe | `BOUNDARY_ONLY` / `PROBE` only; records `PROBE-###`; never `FIX-###`, `VAL-###`, WBS, or acceptance |

Missing required visual input is `BLOCKED: VISUAL_EVIDENCE_MISSING`. Say "blind, text-only" and so on, never just "blind".

## ID prefixes

`E-###` evidence · `REQ-###` requirement · `INF-###` inference · `Q-###` question · `A-###` assumption · `US-###` story · `INT-###` interaction · `FIX-###` fixture · `VAL-###` validation · `PROBE-###` exploratory observation · `WBS-###` / `AC-###` after approval. Keep evidence, fixture, validation, and probe IDs distinct.

## Stop codes

| Code | When | Action |
|------|------|--------|
| `SOURCE_UNAVAILABLE` | the source cannot be read through an approved surface | stop and report the surfaces tried |
| `SUPPORTED_TOOL_UNAVAILABLE` | no read-only tool or live schema | stop; no guessed fallback |
| `BOUNDED_READ_UNAVAILABLE` | a large read cannot be narrowed | stop and report the unreviewed scope |
| `SCOPE_OR_AUTHORITY_AMBIGUOUS` | sources disagree or coverage is unclear | record the conflict; ask only the blocking question |
| `ACCESS_REQUIRED` | authentication, permission, or private data is needed | stop; handle no secrets beyond the approved flow |
| `BLOCKED: VISUAL_EVIDENCE_MISSING` | a required render or crop is missing or fails provenance | block the row, `Fixture: N/A`, no readiness claim |
| `BLOCKED: PLATFORM_CONTEXT_MISSING` | required platform or host-shell context is unavailable | same, or declare a platform-neutral boundary |
| `AMBIGUOUS_BEHAVIOR` | behaviour is unclear | keep the alternatives as `Q-###` |

Never blind-retry an external read that may have returned a partial result: inspect the persisted output and record its version first.

## Completion report

Cover: the spec path and trigger; sources and the scope inspected, with omissions; the encoded baseline, Props and ownership decisions, read-only boundary, and mode; the final render and technical results (identity, viewport, dimensions and hash, scroll, overflow, clipping, inertness, landmarks, pair provenance); readiness per scope, apart from technical results; checklist and WBS status; remaining gaps, conflicts, and blockers. A technical pass never promotes exploratory work.
