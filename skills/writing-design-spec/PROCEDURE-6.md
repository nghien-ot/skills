# Phase 6 — Plan only after approval

Detail for step 6 in `SKILL.md`; shared rules in `PROCEDURE-SHARED.md`.

## Independent audit

- The spec author implements nothing. An independent implementer receives only the mode packet (never the source or an unlinked screenshot); an independent validator renders, captures, and compares, and records the evidence role in `VAL-###`. Exploratory work records `PROBE-###` and no `VAL-###`.
- Any render attempt, including `BOUNDARY_ONLY`, ends with a final integrated render after the last correction at the exact target viewport, with native dimensions and hash, identity and scroll state, overflow, clipping, inertness, and required landmarks checked. This promotes nothing.
- A recovered browser, proxy, or source surface starts a new evidence epoch: invalidate old tokens, snapshots, and negative findings, re-verify the positive control, and rerun.
- Round-trip gate for a self-contained claim: a second engineer or agent implements from the spec without seeing the source until the render is sealed; then compare natively and magnified.
- Compare shell and region order, bounds, alignment, gutters, and rhythm; inner geometry; typography, copy, line-end transcript, width, wrap, truncation, counts, and timestamps; surfaces and colours (border pixels apart from fill), icons, mixed-weight ink bounds, affordance states; overflow, clipping, scroll, and the read-only boundary.
- Implementer, validator, and MR packets carry the same `INT-###` inventory, actionability classes, evidence rows, and open questions. A default screenshot cannot prove interaction parity.
- **Discrepancy ledger** fields: component, evidence or fixture, observed result, expected result, one classification, action, status. Compare geometry and proportions, spacing, typography, colours and surfaces, borders and radii, icons and assets, content density and order, states, overflow, and below-fold behaviour.

  | Classification | Action |
  |----------------|--------|
  | `spec omission` | add the missing constraint to the packet, fixture, crop, or boundary; rerun |
  | `spec prescription error` | correct the contract; rerun the contradiction and holdout checks |
  | `implementation defect` | fix the implementation; rerender |
  | `source conflict` | record both `E-###` IDs and property-level precedence; resolve, or ask or stop |
  | `external/browser infrastructure issue` | preserve evidence, remediate, recapture, rerun |

  Classify infrastructure failures as infrastructure and missing constraints as spec omissions. An unresolved discrepancy blocks `EVIDENCE_READY` and WBS for that portion; widening a boundary to hide one is not allowed. Re-scope any deviation that proves broader than registered.

## Readiness gate

Ready for WBS and implementation when all hold:

- every in-scope page, route, viewport, and state has a source reference and a portable render;
- every comparison passes the fresh paired-artifact gate: run-unique distinct paths, matching native dimensions, the same target CSS viewport, route or frame, state or fixture, and boundary, a verified hash, producer or method, and epoch; a missing, stale, reused, ambiguous, hash-mismatched, or mismatched pair blocks readiness;
- exclusions are explicit; the coverage matrix has one status and evidence row per visible region and one positive-control `E-###` per route, frame, and state;
- each `EVIDENCE_READY` boundary has a complete per-element contract, no open question, a standalone baseline separating sourced from estimated values, a linked `FIX-###`, and a linked `VAL-###`;
- every material requirement maps to an `E-###`; every source conflict has an owner, property-level precedence, and a resolution;
- any page-content, host-shell, or whole-viewport parity claim has a retained, hashed integrated render of the whole claimed boundary with qualitative review (a crop or MAE cannot satisfy a broader boundary);
- `VAL-###` names the render owner, harness provenance, viewport, dimensions, route, state, boundary, fresh paths and hashes, method, epoch, evidence role, comparison scope, ledger, and outcome;
- the independent implementation pass used only mode inputs.

Otherwise mark the document `DRAFT` and list what is missing. Table and list column width bases take no equal-columns default; redaction is done and temporary captures are deleted.
