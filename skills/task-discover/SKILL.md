---
name: task-discover
description: Use when a task's discover phase starts, because every issue needs evidence and the work needs deliverable scopes before planning. Maps, settles unknowns, splits scopes.
disable-model-invocation: true
---

# task-discover

Input: `<task-dir>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session first. Your brief carries the task statement and the constraints that bind it. You run in the task worktree; commit only the `discover` unit's paths.

Map what exists and what it touches, completely, then propose the scopes the plan phase works in; leave how to fix each issue and which option is better to the plan phase.

## Steps

1. **Split the task into issues.** List every distinct problem, change, or question the task statement contains, and the repos and areas likely involved. A design or approach doc that the task statement or its source links is binding input: read it in full (a docs page through whichever tool the session has for it), and record each decision it states as a constraint on the issue it governs, quoting the line, so the plan phase builds that decision rather than an alternative. The task source outranks the docs it links: where a linked doc's decision contradicts the source, quote both under `## Open questions` and let neither win. Done when each part of the task statement maps to at least one issue and each decision in a linked design doc is quoted against its issue.

2. **Investigate each issue** with one subagent per issue, run in parallel (the issue-investigation track in `DELEGATION.md`). Brief each one to establish:
   - **Functionality affected**: features, services, endpoints, jobs, users; entry points and callers.
   - **Security**: auth, data exposure, injection, secrets, permissions. Write `none found` only after looking.
   - **Scope**: every repo, module, and file involved, and where the boundary of the affected area lies.
   - **Evidence**: `repo/path:line` references, related MRs, commits, pipelines.

   **Code comes from local clones.** First list the repos the issues touch; use your code-search tool only to find which repos those are. Then run `py3 <task-rules>/scripts/task_git.py clone <repo-url>` for each, once, before briefing anyone, and record its `HEAD`. Subagents search those clones (`rg`, `git grep`, `git log -S`/`-G`, `git blame` at that `HEAD`) and cite `path:line@HEAD`. Your merge-request platform's tools are for what a clone doesn't hold: MRs, pipelines, issues, and repos you can't clone. For live telemetry (metrics, logs, RUM, monitors), the subagent follows the `observability` skill, from its `SKILL.md` path.

   Done when every issue has all four parts backed by evidence.

3. **Sweep for what was missed.** Run each sweep below as its own track, offloaded or given to a subagent as the coverage-sweeps row of `DELEGATION.md` says, briefed with the issue list so far and a positive control (a known caller or match the sweep must find). Every new area a sweep finds becomes a new issue, investigated as in step 2:
   - **Callers and dependents:** every consumer of each affected symbol, endpoint, event, table, or config key, across all repos, not only the one that was first found.
   - **Same pattern elsewhere:** search for the same code shape, query, or misuse in other modules and repos.
   - **Data and config:** schemas, migrations, feature flags, environment config, and infra that the affected paths read or write.
   - **History:** recent MRs, commits, reverts, and incidents touching these areas, plus open MRs that would collide.
   - **Tests and docs:** existing tests, fixtures, and documentation that describe or assert the current behaviour.
   - **Fresh eyes:** one subagent gets only your brief and the issue titles, and lists what a reviewer would expect to see covered that isn't.

   Repeat the sweeps on the new issues until a full pass adds nothing. Done when the last pass of every sweep reports no new area.

4. **Settle the unknowns.** Before any question reaches the plan phase or the user, look for its answer where people have already written it: chat (a workspace search, then the thread), docs (a page search), issue-tracker tickets and their comments, and MR discussions, each through whichever tool the session has for it. List a source with no tool as not searched. Run one subagent per batch of questions; each answer cites its link and quotes the line that settles it. Done when every unknown is either answered with a cited source or listed as open with the sources searched and the queries run.

5. **Write one discovery file per issue**, `discover/D<NN>-<slug>.md`, with: the title, the four parts from step 2, `## Tried and ruled out` (each query or check that failed, misled, or was retracted, with why, and every weak negative marked weak), related discoveries (ID plus one line), `## Answered` (each unknown step 4 settled, with its link and quote), and `## Open questions` (what step 4 could not settle and the plan phase must decide, phrased as questions, without answers). Each file stands alone. `## Needs human` holds only what blocked the discovery itself, such as missing access. Done when every issue from steps 1–3 has its file.

6. **Write `discover/COVERAGE.md`**: each sweep with what it searched (queries, repos, paths) and what it found, plus the areas deliberately not searched and why. Done when every sweep from step 3 has an entry.

7. **Split the work into scopes** in `discover/SCOPES.md`. A **scope** is one **deliverable**: an outcome the requester can accept, ship, or drop on its own. Each scope becomes one plan and one implement unit, and the plan carries every repo, layer, contract, and test that outcome needs, shipped as several MRs through its `## MR units` when it spans repos. A task asking for one outcome is one scope, however many repos or discoveries it touches: "route case CreateEntity by vendor" is one scope, its routing seam, vendor client, cross-repo contract, field mapping, and tests all inside it.
   - Start from one scope for the whole task. Split off a second only when both parts are deliverables: each delivers value the requester would accept without the other, and neither needs a contract the other introduces.
   - Discoveries map issues, not scopes: several discoveries usually land in one scope row.
   - Write one table row per scope: `| P<NN> | <title> | <D<NN> list> | <repos and files> | <depends on> |`, numbered `P01` up. A task with more than one row says under `## Why split`, one line per extra row, what the requester gets from it alone. Under `## Not in scope`, list each discovery that needs no change, with why.

   Commit with `task_git.py commit "$TASK_WORKTREE"`. Done when every discovery sits in exactly one scope row or under `## Not in scope`, no file appears in two rows, and everything is pushed.

End with the session-result block.
