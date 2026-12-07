# MR boundaries

An MR lives in one repo, so the unit is scoped by repo, and the implement session opens one code worktree and branch per repo. Split when a seam lets a reviewer settle one question before reading the next; never split only to make MRs smaller.

- **Seam inventory, per repo.** List what each repo's unit contains: schema or contract, generated code, authz or policy, hand-written logic, shared UI primitive, feature UI. More than one seam means split, or name why the parts cannot be judged apart.
- **Good seams:** a proto, OpenAPI, or schema change with its regenerated code, then the implementation; a DDL migration, then the code that reads it; a shared UI primitive, then the feature using it; business logic, then its handler, authz, and UAT.
- **Mixed review modes split:** generated or mechanical diffs (codegen, mocks, renames, moves) bury hand-written logic.
- **Keep together** what cannot be judged apart: a stub, interface, or flag with no settled contract behind it.
- **Stand alone:** the unit compiles, passes its own tests, and is safe to merge and deploy before its successors. Stubs such as handlers returning Unimplemented are fine when they keep that true.
- **Size, per repo:** about 5 changed files, 10 at most; more only for codegen, a large contract change, or a mechanical refactor, with the reason named.
- **Dependencies are real edges only:** a unit needs another's API, contract, behaviour, or artifact to compile, test, or meet the accepted behaviour. Independent units branch from the same verified base, in parallel. Within a repo, stack only on a real edge (the stacking rule in `task-rules`). Across repos the edge is a blocking-MR dependency, listed under `## Depends on` and in the units table. Never stack to fix review order, and never wait on a merge, deploy, or DDL: stack onto it and validate the stack locally. Generated artifacts belong to the unit holding their source change.
- **Migrations:** list every DDL or DML the plan needs (schema change, backfill, cleanup drop) as a unit-like node with environment and owner, so none hides as a todo.

`## MR units` in the hub is a table with one row per repo: `Repo | Seams | Files (estimate) | Depends on`. A unit's files never overlap another unit's, so units cannot conflict.

When the inventory or size says a repo's work is more than one unit, the plan covers its first unit. List the rest under `## Follow-up units` (`Repo | Seam | Depends on | Files (estimate)`, plus a small Mermaid flowchart for 3 or more units with real edges) and add a `blocking` needs-human item recommending the split. The grill's scope question decides, and the orchestrator adds the new discovery and plan units in feedback mode. Run the inventory on this plan's own work; another plan's MR count is no template.

Done when each repo has its seam inventory and size estimate, and every real dependency edge (cross-repo ones included) and follow-up unit is listed.
