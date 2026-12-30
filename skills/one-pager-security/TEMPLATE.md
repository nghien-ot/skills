# Security Initiative template

Read before drafting (step 3), for the sections, their questions, and where each fact lives.

The shape of the one-pager. If your team has its own template, use its headings instead. Each section lists the question it answers and where the facts live. Keep the headings exactly.

```markdown
# Security Initiative: <title>

**Owner:** <name or team> · **Target go-live:** <date> · **Estimated effort:** <engineer-days>

## 1. Problem and attack surface
**Problem:** <what was found, why it matters, the current workaround>
**Affected surface:** <portals, users, data flows, and systems that may expose sensitive data; name what was and was not checked>

## 2. Proposed solution
<the solution: which sensitive data is removed or redacted, where the control runs, what monitoring is restored>
- <other monitoring that will catch these issues early>
- <the systematic change that stops the same gap in new products and portals>

## 3. Success metrics
<measurable outcomes and their scope>

## 4. Verification and evidence
**Validation:** <how it is tested and where it is checked>
**Evidence / sign-off:** <test results, safe sample records, reviewer>

## 5. Rollout and delivery
**Milestones:** <implementation date> · <validation date> · <go-live date>
**Dependencies or risks:** <teams, access, decisions, blockers>

Sources: <task files the facts came from>
Open questions: <numbered list, empty when none>
```

## Where each answer comes from

| Field | Question it answers | Source in the record |
|-------|---------------------|----------------------|
| Title, Owner | what is this and who answers for it | `TASK.md`; the owner may only be a `G` decision or a grill answer |
| Target go-live, Effort | when, and how much work | plan rollout and file estimates (`PLAN.md`); an engineer-day total is the sum of the plans' estimates and says it is an estimate |
| 3. Success metrics | how we would measure "done" | acceptance conditions from the grill (`G` decisions) and `TEST-PLAN.md`; an unset threshold is `TBD:` |
| 5. Milestones | three dates | plan rollout; unset dates are `TBD:` |

A strong page names the mechanism and the number ("`<N>` views carry `<param>` in `<field>`, 30 days, prod") and states plainly what is still undecided.
