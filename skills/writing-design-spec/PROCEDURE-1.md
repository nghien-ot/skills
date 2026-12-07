# Phase 1 — Explore, read-only

Detail for step 1 in `SKILL.md`; shared rules in `PROCEDURE-SHARED.md`.

## Explore reachable behaviour (before classification or Props)

- Verify the route or frame, fixture, exact target viewport, named state, and one positive-control landmark.
- Traverse every reachable in-scope behaviour and item variant, including initial, intermediate, below-fold, and restored states, with page and nested scroll owners and offsets.
- Exercise pointer, keyboard, hover, focus, tabs, selection, expansion, navigation, and local input. Type only synthetic text into a local, reversible, non-mutating field. Never submit, send, edit, resolve, upload, delete, or invoke external generation.
- Per trigger record `INT-###`: baseline → trigger → result artifacts, a scoped positive-control `E-###`, the visible, focus, and scroll deltas, the target, and a reset recipe. Classify the candidate as `DECORATIVE`, `STATIC_CONTENT`, `ACTIONABLE_READ_ONLY`, `ACTIONABLE_MUTATING`, `DISABLED`, or `UNKNOWN`, and its trigger as `REACHABLE`, `NOT_OBSERVED`, `INACCESSIBLE`, `AMBIGUOUS_BEHAVIOR`, or `OUT_OF_SCOPE_MUTATION`. The middle three need a `Q-###`; write `N/A` with a reason where scroll or input does not apply.
- Build the variant matrix first: rows for the observed current fixture, reachable same-template variants not observed, and unresolved ones, including loading, empty, error, long-value, alternate-case, and every terminal or lifecycle state (New, In-progress, Resolved, Closed, Merged). A state not seen is `NOT_OBSERVED`, never "unsupported".
- Only then decide `standalone`, `list-only`, or `master-detail`.
