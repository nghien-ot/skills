# UI plans

For any plan that changes a rendered surface and has a design source (Figma, mockup, prototype). The design package is the single UI contract; the hub links it and never restates it.

1. **Design package.** In the plan folder, `design/DESIGN.md` and `design/QUESTIONS.md` (open points as canonical `Q-###`), plus a component spec per component with its interaction and state matrix. Load the `writing-design-spec` skill and follow its phase-gated workflow. Reference images are media: save them with `evidence.py dir <task-slug> plan-P<NN>` (run it in the plan session), never in a repo; the package cites them by manifest path.
2. **Reference freeze.** One authoritative source, through approved read-only access: the exact route, frame, and state, captured at the audit's primary viewport (1366×768) and at the sweep viewports `test-change/VISUAL-AUDIT.md` lists, with provenance for each capture. Capture with a subagent that has the access. An unavailable source or capture is `BLOCKED: VISUAL_EVIDENCE_MISSING`, a `blocking` item.
3. **`## UI scope` block in the hub:** links to `DESIGN.md` and `QUESTIONS.md`; the source, route, frame, state, and viewport; in-scope and excluded regions and states (terminal states of a lifecycle object included); a `Readiness:` line:
   - `READY`: package complete, reference frozen, no open `Q-###`;
   - `DRAFT`: package exists with open `Q-###`;
   - `BOUNDARY_ONLY`: no package or a recorded waiver, so the plan covers only the boundary of the surface;
   - `BLOCKED: VISUAL_EVIDENCE_MISSING`: the source or capture is unavailable.

   Then the acceptance render: the integrated route, fixture or state, and viewports that will be compared with the reference.
4. Every `Q-###` that affects direction is a decision row in the hub, citing its ID. Unresolved anatomy, semantics, or source conflicts block acceptance until resolved or narrowed out of scope.
5. **Test plan.** `TEST-PLAN.md` gets one visual-audit scenario per design state and interaction at the primary viewport, one per responsive state across the sweep, and one Group B scenario per impl-only state the plan adds (loading, error, hint, empty), run per `test-change/VISUAL-AUDIT.md`. HTTP 200, landmarks, accessibility, DOM, and geometry checks are positive controls only; they never establish visual fidelity.

Done when the package exists or the waiver is recorded (readiness `BOUNDARY_ONLY`), the reference is frozen (or the blocking item is raised), the `## UI scope` block is in the hub, and every state in `DESIGN.md` and every impl-only state has a visual-audit scenario.
