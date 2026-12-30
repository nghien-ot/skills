# Merge request description

Read at `raise-mr` step 3, when writing or refreshing the MR description.

The description helps a reviewer decide; it is not a work log. It describes the branch as it is now, for someone who can open your merge-request platform, issue tracker, and shared docs, but not the tracking repo, local files, or agent sessions.

## Structure

Use the repo's MR template when it has one (`.gitlab/merge_request_templates/`, `PULL_REQUEST_TEMPLATE.md`), read from the target branch. Keep its sections, headings, and checklist order. Fill in only the fields the creator owns, and only from verified evidence. Leave the reviewer-owned checklist items present and unchecked, and mark items that don't apply `N/A` with the reason.

Without a template:

```markdown
## Summary
One line.

## Problem
What was broken, missing, or slow, for whom.

## Fix
What changed and why it solves the problem.

## Changed files
Grouped by purpose.

## Testing evidence
Per change type; each scenario in a collapsible <details> block.

## Unverified
What could not be checked, and why.

## Risks and rollback
Flags, migrations, rollback method.

## Out of scope
```

Aim for 150–250 words of prose, not counting the evidence blocks. A fact appears once. A diagram, when one helps a reviewer, follows the `mermaid-diagram` skill.

## Evidence in the description

Present each scenario as a before/after pair, per `EVIDENCE.md` in the `task-rules` skill. Show screenshots side by side in a two-column table (`| Before | After |`). Embed images and videos with the Markdown that the upload returns, and label each one (viewport, route, state, role, SHA). When the unit had a visual audit (`test-change/VISUAL-AUDIT.md`), add its design/build pairs at the primary viewport the same way (`| Design | Build |`), plus the sweep pairs that carry a finding, and the audit's counts. When the repo documents a hosted URL for the branch build, link it. When the repo has no rendered surface, write `Visual evidence: N/A — no rendered surface changes`.

When the task has a design source, each screenshot table instead takes the Prototype column and the `Known gaps` bullet that `EVIDENCE.md` (Before and after) in the `task-rules` skill prescribes.

## Standalone for an outside reviewer

- State the decision or dependency in plain words, instead of a pipeline ID (`D03`, `P02`, `R2-1`) or a file name like `PLAN.md`, `SPEC.md`, `TASK.md`, or a handoff.
- Link other MRs by `!iid`, and a ticket or spec by its shared URL; quote the line the reader needs.
- Run `mr.py lint <description-file>` before publishing; it holds the leak pattern. Rewrite every hit.

## Revising

Every update rewrites the whole description to the current state, after re-reading it end to end:

- Replace superseded evidence, SHAs, and screenshots; keep only the strongest artifact for each claim.
- Re-check every hedge ("not verified", "pending", "not reachable"). Remove it the moment it stops being true.
- Leave out investigation history and earlier review rounds; they belong in commits and threads.
- `mr.py lint` also runs the history grep; rewrite every hit as a statement of the current state.

`mr.py put` checks that the intended text is present byte for byte; whenever you drop text, pass each stale string, one per line, as its `<stale-strings-file>` so it checks each one is absent.

## Formatting

Write the description to a temp file with real newlines and publish it with `mr.py create` or `mr.py put <worktree> <iid> <description-file> [<stale-strings-file>]`, which reads it back exactly. A description showing literal `\n` gets re-applied from the file with `mr.py put`.
