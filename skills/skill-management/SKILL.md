---
name: skill-management
description: Use when creating, revising, reviewing, or pruning a skill, because skill quality controls routing, safety, and reliable execution. Maintains a lean, evidence-backed corpus.
---

# Skill management

## Core contract

Use this numbered workflow for every skill creation, revision, review, consolidation, or retirement:

1. Route the request to a concrete trigger and check for competing skills.
2. Verify the exact owning path, repository boundary, applicable instructions, current skill, and supporting evidence.
3. For UI/Props-facing skills, prove reachable states, interactions, and edge cases before changing the API or design rule.
4. Write a short core contract covering trigger, scope, safety boundary, and completion evidence.
5. Add only the essential executable detail, using one canonical procedure.
6. Validate routing, behavior, safety, references, concision, and the smallest useful structural or behavioral checks.
7. Prune duplicated, stale, speculative, or non-decision-changing material.

Before editing, require an explicit skill-maintenance request. Stop if ownership is ambiguous, evidence is speculative, the action boundary is unclear, or the change would create competing authorities. Do not invent a fallback or preserve an unsupported rule.

In a dirty checkout, before any delegated or direct edit, record `git status --short --untracked-files=all` and `git diff --name-status -- <approved-paths>`. Classify each target as tracked or untracked and note unrelated pre-existing changes. Pass this baseline and the exact write scope to delegated editors; after editing, compare the status and approved-path changed paths with the baseline before validation or reporting. Without provenance, do not stage, revert, attribute, or publish unrelated changes. For external or global settings edits, record only a sanitized path/key summary and never secrets or values.

A completed change must prove:

- **Routing:** the concrete condition that should load the skill;
- **Ownership:** the exact global or repository-owned path;
- **Behavior:** a source, supported tool output, verified run, or authoritative documentation;
- **Safety:** the authorization boundary, ambiguity rule, and stop condition where applicable;
- **Completion:** focused structural or behavioral validation.

1. Make the frontmatter description explain **when to load the skill and why it matters**, following the routing description rule below.
2. Put scope, prerequisites, the numbered workflow, evidence requirements, and stop conditions on the first screen.
3. Keep one canonical procedure. Do not repeat it later in different words.
4. Encode only repeatable, verified behavior. Exclude incident diaries, credentials, real identifiers, and speculative workarounds. Write each rule for the whole class of task, not the run that taught it. Leave out the current task's names, values, one-off user choices, and "once this happened" anecdotes. Generalize a learning into the rule it implies, or use a placeholder.
5. Prefer explicit allowed surfaces and named blockers over open-ended exploration.
6. Validate routing, behavior, safety, references, and concision before treating the update as complete.

One successful incident may justify a narrow verified rule, not a universal claim. If removing a paragraph changes no decision, action, evidence requirement, or safety boundary, remove it.

## Scope and ownership

This skill governs global and repository-owned skill creation, revision, review, consolidation, and retirement. It does not perform the domain workflow described by those skills.

Preserve repository-owned skills in their required checkout and global skills under the configured global skill root. Reference authoritative cross-cutting skills instead of copying their full policies; restate only the local rule needed to make the procedure executable.

A repository-owned skill (for example a package-level `.agents/skills` or `.claude/skills` inside an application codebase — not a global skill under `~/.agents/skills`/`~/.claude/skills` or a personal skill repository such as a shared skill set) is edited directly on that repository's main checkout, on its default branch, as an uncommitted change. Do not create or check out a skill branch, commit, push, or open an MR for it unless the user explicitly asks to publish those skill changes — the standing Git-publishing authorization does not extend to skill changes. When the user does ask to publish, preserve any remaining skill edits, publish only the requested skill files, never mix them into an application MR, and return the main checkout to its default branch afterward.

## Routing description

Treat frontmatter as a routing contract, not a miniature runbook.

Use this shape:

```text
Use when <generic trigger>, because <why>. <how in at most 8 words, optional>.
```

Name only the generic trigger and a plain-language why. Never include a channel name, tool or CLI name, path, URL, example, list of sub-capabilities, "Not for" clause, or reference to another skill; those belong in the body. A product name stays only when the user would say it to trigger the skill, such as GitHub. Target 100-180 characters, 200 max.

Never put a bare `#` in a description: YAML treats ` #` as a comment and silently truncates the rest.

## Required document shape

Use only sections that affect execution, but keep this order when applicable:

1. **Core contract** — scope and ordered flow in a few lines.
2. **Prerequisites and readiness** — what must be proven before mutation or expensive work.
3. **Evidence and allowed surfaces** — approved interface and completion condition for each external step.
4. **Procedure** — the minimum steps needed to perform the workflow.
5. **Retry, ambiguity, and failure rules** — when to inspect, retry, or stop.
6. **Security and data boundaries** — only skill-specific constraints.
7. **Report shape** — evidence required to claim completion.

Keep critical rules near the top. A late stop condition is effectively hidden under time pressure.

## Size budget and satellite documents

`SKILL.md` carries the high-level model and the happy path, and **must stay under 200 lines**. It is the file an agent
reads under time pressure; every line competes with the lines that decide the task.

Move nuance, exceptions, unhappy paths, long tables, detailed procedures, and worked reasoning into satellite Markdown
files in the same directory as `SKILL.md`. Split them by the step or decision they serve, not by document length —
`boundary.md` and `call-surface.md` route better than `part-1.md` and `part-2.md`.

Rules for the split:

- Each satellite opens with one line naming the parent step and the condition for reading it.
- `SKILL.md` lists its satellites in a short table saying **when to read each one**, and each step points to its own
  satellite inline. A satellite nothing references is unreachable.
- Every binding safety rule, authorization gate, and stop condition stays in `SKILL.md` as at least a one-line
  imperative, even when its procedure lives in a satellite. An agent that reads only `SKILL.md` must not be able to
  take an unsafe action.
- Never point at a satellite for content it does not contain. When you cut a paragraph out of `SKILL.md`, confirm it
  landed in the file the pointer names.
- **Verify the split against the pre-split file, section by section.** Diff the old version against the *union* of the
  new `SKILL.md` and every satellite, and name any rule, constraint, table row, or stop condition that now appears in
  none of them. Compressing a sentence silently drops its trailing clause, and a line-count target creates constant
  pressure to do exactly that. Rewording is fine; a rule that survives in no file is a regression, and the line budget
  never outranks keeping one.
- Do not restate a satellite's content in `SKILL.md`. One canonical location per rule still applies across the set.

Growth past the budget is a signal to re-split, not to raise the budget. If a skill cannot be expressed in under 200
lines plus satellites, it is probably two skills.

## Authoring rules

- Write for execution under pressure: short imperative sentences; use concise bullets and checklists before prose.
- Put the happy path before exceptions.
- Give each external step one owner, supported surface, prerequisites, and completion evidence.
- Do not reopen completed evidence for unrelated reverse engineering.
- Prefer deterministic fields, IDs, schemas, and controls over natural-language search or inferred matches.
- Separate environment trust from action authorization.
- For irreversible or externally visible actions, define preflight, exact-one scope, checkpoint, and readback.
- Never blind-retry an ambiguous mutation; inspect persisted state first.
- Name blockers such as `LOGIN_REQUIRED`, `SUPPORTED_TOOL_UNAVAILABLE`, or `AMBIGUOUS_MUTATION` and stop.
- Keep only stable, bounded commands and current source/tool contracts.
- Refer to external tools by capability ("a tool that gets a chat channel's history"), not by setup-specific server, proxy, or tool names. Those names and argument shapes differ across machines and change over time; tell the agent to discover the matching tool and check its live schema instead. Name a specific tool only when the skill itself owns that tool, such as a bundled script.
- Use placeholders; omit secrets, tokens, environment values, PII, incident IDs, and raw payloads.
- Do not preserve obsolete guidance as incident narrative; delete it or mark the replacement.

## Validation

After every material update:

1. Validate frontmatter, routing, first-screen flow, paths, schemas, references, and stop conditions.
2. Search for duplicated flow, contradictions, stale workarounds, and incident-specific data.
3. Confirm prerequisites precede irreversible work and completion claims have downstream evidence.
4. For UI-facing rules, inspect the initial viewport and at least one below-fold or scroll state; first-screen-only review is incomplete.
5. Require a known-present positive control for every absence or non-occurrence claim. If it fails, report the result as inconclusive.
6. Check `wc -l SKILL.md` against the 200-line budget and verify every satellite pointer resolves.
7. Run the smallest relevant structural or behavioral check.
8. Use an independent read-only review for broad, safety-sensitive, or materially restructured skills.

A skill is not complete merely because Markdown renders. It must route correctly and constrain real execution.

## Maintenance loop

- **Promote:** add a learning only after evidence shows it is repeatable and belongs to this skill.
- **Consolidate:** merge overlapping skills or sections around one canonical trigger and procedure.
- **Prune:** remove duplication, stale commands, expired workarounds, and explanations that do not change behavior.
- **Refresh:** revalidate volatile tools, schemas, URLs, permissions, and environment assumptions when evidence changes.
- **Retire:** remove or redirect a skill whose trigger is obsolete; do not leave two competing authorities active.

Keep operational history in a task ledger, handoff, issue, or source-control history—not in the live procedure.

## Completion report

Report only:

- skill path and routing trigger;
- material rules added, changed, consolidated, or removed;
- validation performed and result;
- remaining evidence gaps or named blockers.
