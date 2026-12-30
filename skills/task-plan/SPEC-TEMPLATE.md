# SPEC.md template

Read at `task-plan` step 6, when writing or revising `SPEC.md`.

The spec is synthesised from the plan, the discovery, and the recorded decisions. It contains no interview questions; open points go under `## Needs human`. Use the repo's domain vocabulary and respect its ADRs. It contains no file paths or code snippets, because they go stale. The exception is a decision that a shape (state machine, schema, type) states more precisely than prose; trim that shape to the decision.

```markdown
## Problem Statement
The problem from the user's perspective.

## Solution
The solution from the user's perspective.

## User Stories
A long, numbered list covering every aspect of the change, each story id'd `US<n>` so `TEST-PLAN.md` and the reviews can cite it:
1. **US1** As a <actor>, I want <feature>, so that <benefit>

## Implementation Decisions
- modules built or modified, and their interfaces
- architectural decisions, schema changes, API contracts, specific interactions
- technical clarifications

## Testing Decisions
- what makes a good test here: external behaviour only, never implementation details
- the seams under test (prefer existing seams and the highest one possible; ideally one), with what each catches and misses
- which modules get tested, and the prior art in the repo

## Out of Scope

## Further Notes
```
