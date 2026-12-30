---
name: writing-design-spec
description: Use when writing a design spec for UI work from a design-tool file, mockup, or rendered artifact, because implementers need every state and value tied to its source.
---

# writing-design-spec

Turn a design source and requirements into a specification an engineer can implement from alone. Write no code, edit no source design, and invent no behaviour. Under the task pipeline this is the `design/` package of a UI plan (`task-plan/UI.md`).

## Contract

- **Evidence-linked.** Every material claim cites a stable ID (`PROCEDURE-SHARED.md`). Label statements `Observed`, `Required`, `Inferred`, `Estimated`, `Recommended`, or `Open question`.
- **Visual claims come from renders.** Parity, verification, and acceptance are screenshot comparisons plus human review. DOM, CSS, geometry, accessibility, and prose support contracts and diagnosis; they establish no visual pass.
- **Scope controls win.** A stated viewport or "read-only, no actions yet" overrides template coverage: keep the headings and mark the excluded work.
- **Visible affordance is not behaviour.** Describe the affordance; record its behaviour only when observed or required, and defer mutation work unless it is in scope.
- **Evidence media stays out of repos.** Reference captures live where the host's rules say; under the task pipeline that is the evidence folder (`py3 <task-rules>/scripts/evidence.py dir`), and the package cites them by manifest path. Standalone, keep them beside the spec.
- **Questions and assumptions are numbered and global.** Allocate every `Q-###` and `A-###` through `design/QUESTIONS.md`; the caps and authority limits are in `COMPONENT-TEMPLATE.md`. Use an assumption only for an evidence-backed, low-impact, reversible choice. Map every source `Q-###` to a canonical question or assumption; none is dropped or silently answered.

## Package

```
design/
  DESIGN.md            compact review index: scoped tree, variant matrix, inventory, ownership, Fixed/State/Props design, baseline, stories, coverage
  QUESTIONS.md         the one register of Q-### and A-###
  components/xx_<name>.md      one packet per scoped visible component (zero-padded, lowercase snake_case), template in COMPONENT-TEMPLATE.md
```

## Workflow (mandatory for every UI source)

Apply to design-tool files, prototypes, mockup URLs, local artifacts, and screenshots. A PRD alone is requirements evidence. Each step names its own detail file; shared rules (modes, ID prefixes, stop codes, the completion report) are in [`PROCEDURE-SHARED.md`](PROCEDURE-SHARED.md).

1. **Explore, read-only** ([`PROCEDURE-1.md`](PROCEDURE-1.md)). Verify source identity and a landmark; open as many reachable exemplars as practical; exercise every safe non-mutating behaviour (click, scroll, switch, expand, hover, focus); separate fixed scaffold from hydrated values; record the fixture apart from loading, empty, error, long-value, and alternate-case states. Done when a reachability matrix covers the exemplars, and no component packet exists yet.
2. **Map a lean tree** ([`PROCEDURE-2.md`](PROCEDURE-2.md)) of page or shell, tabs, selected region, and obvious children. Ownership is a hypothesis; invent no APIs or fields. Done when the tree is drawn.
3. **Gate scope** ([`PROCEDURE-3.md`](PROCEDURE-3.md)). Choose the in-scope page, regions, states, and behaviours, and the exclusions (mark them `EXCLUDED`). Ask the human to confirm scope here through `hitl` (an `approval`, with the reachability matrix and captures as evidence); a user-supplied scope is recorded as a decision and never broadened. Done when scope and exclusions are recorded.
4. **Explore the selected boundary** ([`PROCEDURE-4.md`](PROCEDURE-4.md)) rigorously: nested tabs, scrolling, loading, empty, error, long-value, alternate-case, and reset behaviour, all read-only. Create one packet per scoped component, finalize the variant matrix and the ownership-neutral inventory, then run the rendered-value completeness gate. Done when every scoped component has a packet with focused evidence.
5. **Write `design/DESIGN.md`** ([`PROCEDURE-5.md`](PROCEDURE-5.md)) and stop for design-spec review. Under a plan's discovery the plan DRAFT surfaces the scope and every direction-affecting `Q-###` as decisions, and the user's approval of the DRAFT approves the spec. Done when the index links every packet, its evidence, and its coverage.
6. **Plan only after approval** ([`PROCEDURE-6.md`](PROCEDURE-6.md)), per the planning skill. The spec holds no WBS or implementation plan.

## Reference-comparison phase (every UI implementation)

1. **Freeze the reference:** one authoritative source via an approved read-only surface, with the exact route or frame, named state, target CSS viewport, a retained capture, and its provenance. Missing source or capture: `BLOCKED: VISUAL_EVIDENCE_MISSING`. Before declaring a source absent, look for a runnable prototype or deployed implementation; a reachable one is the source.
2. **Separate metadata:** the target CSS viewport is distinct from capture viewport, native dimensions, DPR, and method.
3. **Compare the integrated render** at the same viewport, route, state, and boundary against the retained reference.
4. **Ledger:** classify each material mismatch (`PROCEDURE-6.md`), name the owner, and remediate and re-review or obtain explicit user acceptance. Unresolved material discrepancies stay blocked.

Done when a fresh paired render exists for each boundary and every mismatch has a ledger row and a disposition. For a task-pipeline UI unit this runs as `test-change/VISUAL-AUDIT.md`.

## Rendered-value completeness gate

Run after focused exploration and before any ownership or Props classification, for every claimed capture, in render order:

- list every visible text, number, timestamp, badge, icon, image, URL-backed asset, count, and state or affordance as an exact literal;
- compare at least three reachable same-template exemplars when practical (fewer: all of them); one fixture never proves a value fixed or hydrated;
- for unreadable or unresolved content record the visible literal plus a `Q-###` blocker, never a paraphrase;
- map each item to an evidence ID, one inventory row, exactly one class (`Fixed`, `State`, or `Props`), one component-name owner, and a row in the packet's five-column table;
- a reviewer compares source-capture values with packet rows in render order, because links and structure alone prove nothing;
- fill the baseline's geometry and typography with numbers (padding, gaps, sizes, font size and weight, colour token, line-height, column widths), reading a live page with `getComputedStyle` and bounding rects (`browser.py eval`), or a design-tool node's properties.

Done when no visible item lacks a row, a class, an owner, and evidence. `BOUNDARY_ONLY` limits readiness claims and never waives this gate.

## Classification

Every value in the claimed boundary has exactly one class:

| Class | Holds | Owner |
|-------|-------|-------|
| `Fixed` | hardcoded or translation strings, stable assets, implementation configuration | the rendering component |
| `State` | transient values (selection, expansion, focus, scroll, draft text) | the smallest rendering boundary |
| `Props` | parent-supplied values, backend data, composition values | the supplying component |

Backend origin is metadata, never a fourth class. Props carry raw domain values; the component owns formatting and derived display. Where the source establishes fields, define a domain-rich review model with neutral type names and typed collections; a lossy `{id, label}` scaffold is rejected. A controlled prop or callback needs positive evidence of an external owner. Equal fixture values never prove shared authority.

## Readiness

Use scope-qualified tokens; never a bare `READY` or `PASS`.

| Token | Boundary |
|-------|----------|
| `DRAFT` | incomplete; lists the missing evidence or decision |
| `TECHNICAL_PASS` | named identity, viewport, dimensions or hash, overflow, and landmark checks pass; not visual parity |
| `EVIDENCE_READY` | the named mode-appropriate contract, deterministic fixture, provenance, and validation are complete |
| `VISUAL_PARITY_PASS` / `VISUAL_PARITY_BLOCKED` | fresh paired renders for the named boundary pass (or fail) pixel comparison and human review |
| `MR_REVIEW_READY` | the named MR package is ready for review; claims nothing else |
| `OFFICIAL_ACCEPTED` | a named authorized owner accepted the named scope; never inferred |
| `BOUNDARY_ONLY` | exploratory, evidence-bounded; no production parity or acceptance |
| `BLOCKED: <reason>` | the boundary cannot proceed, for example `VISUAL_EVIDENCE_MISSING`, `PLATFORM_CONTEXT_MISSING` |
| `EXCLUDED` | outside the declared scope; no promise |

Report each scope (component, page content, host shell, whole viewport, production integration, WBS) separately. Stop codes and the completion report are in `PROCEDURE-SHARED.md`.
