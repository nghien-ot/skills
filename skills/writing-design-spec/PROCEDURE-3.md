# Phase 3 — Gate scope

Detail for step 3 in `SKILL.md`; shared rules in `PROCEDURE-SHARED.md`.

## Inventory and freeze sources

- Per source: title, owner, URL or path, version or last-updated marker, access date, scope, authority. A conflict records both evidence IDs, the property, the impact, the owner, the precedence rule, and the resolution; apply only precedence recorded per property, and an unresolved conflict blocks `EVIDENCE_READY` and WBS.
- Freeze the exact viewport(s), route or frame, and state(s); list excluded breakpoints, routes, and states. For partial scope, inventory each omitted region as covered, not observed, inaccessible, or intentionally excluded.
- Per capture keep a local or immutable copy with native pixel dimensions, capture viewport, target CSS viewport (separate), state, SHA-256 (verified after every copy or move), and DPR, method, and date when known. Unknown capture metadata forbids a replay claim; it blocks `EVIDENCE_READY` only if target-render conditions are also unknown. Per run use new distinct paths; never overwrite or reuse a capture.
- Design tool: record the file ID and node ID and classify the node (root, page, section, frame, component). Sites: record the route and artifact identity.
- A URL or prose is not visual evidence: copy the approved render while access exists.
- Keep out credentials, tokens, cookies, signed URLs, MFA, authorization headers, secrets, production or customer data, browser chrome, and unnecessary PII. Use synthetic data by default; ordinary display values stay only with a verified non-production source and recorded publication authorization.
