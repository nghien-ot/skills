# task-discover

Worker for the discover unit of the task pipeline. [`task-phase`](../task-phase/README.md) runs it as the discover unit's long-lived work role: the skill drives its first turn, and later rounds resume the same session for feedback. It finds and maps, then proposes the scopes the plan phase works in; deciding how to fix each issue is left to the plan phase.

## What it does

- Splits the task into separate issues and sends one subagent to investigate each.
- For each issue, records the functionality affected, security impact, scope, and code evidence (`repo/path:line`, MRs, commits).
- Clones each involved repo once (`task_git.py clone`, the shared clone at `../<repo-name>`) and searches it locally with `rg`, `git grep`, `git log -S` and `git blame`, citing `path:line@HEAD`. Platform search is only for finding which repos are involved and for MRs, pipelines, and repos that can't be cloned. Live telemetry goes through the `observability` skill.
- **Coverage sweeps** so nothing is missed: callers and dependents across repos, the same pattern elsewhere, data and config, history (MRs, reverts, incidents, colliding open MRs), tests and docs, and a fresh-eyes pass that sees only the task. Sweeps repeat until a full pass finds nothing new.
- Settles unknowns from what people already wrote: chat, docs, the issue tracker, and MR discussions, each answer cited with its link.
- Writes one `discover/D<NN>-<slug>.md` per issue, which describes what exists, records the settled answers, and lists the remaining `## Open questions` for the plan phase without answering them. Writes `discover/COVERAGE.md`, recording what each sweep searched and found and what was deliberately left out.
- Writes `discover/SCOPES.md`: the task split into deliverable scopes, one per outcome the requester can accept on its own, usually one for the whole task. Repos, layers, contracts, and tests stay inside a scope as its MR units, never scopes of their own. One plan per scope. Discover has no review rounds; you approve the split at the discover gate.

## Requirements

- Git access for cloning, and your merge-request platform's CLI logged in (`gh` or `glab`) for MR discussions.
- For settling unknowns: whichever chat, docs, and issue-tracker tools your sessions have. A source with no tool is reported as not searched.
- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
