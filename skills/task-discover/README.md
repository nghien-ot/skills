# task-discover

Worker for the discover unit of the task pipeline. [`task-phase`](../task-phase/README.md) runs it in round 1 of discover. It only finds and maps; deciding what to do is left to the plan phase.

## What it does

- Splits the task into separate issues and sends one subagent to investigate each.
- For each issue, records the functionality affected, security impact, scope, and code evidence (`repo/path:line`, MRs, commits).
- Clones each involved repo once (`task_git.py clone`, the shared clone at `../<repo-name>`) and searches it locally with `rg`, `git grep`, `git log -S` and `git blame`, citing `path:line@HEAD`. Your code-search tool is only for finding which repos are involved and for MRs, pipelines, and repos that can't be cloned. Live telemetry goes through the `observability` skill.
- **Coverage sweeps** so nothing is missed: callers and dependents across repos, the same pattern elsewhere, data and config, history (MRs, reverts, incidents, colliding open MRs), tests and docs, and a fresh-eyes pass that sees only the task. Sweeps repeat until a full pass finds nothing new.
- Writes one `discover/D<NN>-<slug>.md` per issue, which describes what exists and lists `## Open questions` for the plan phase without answering them. Writes `discover/COVERAGE.md`, recording what each sweep searched and found and what was deliberately left out.

## Requirements

- Your merge-request platform's MCP server, and git access for cloning.
- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).
