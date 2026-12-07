---
name: task-discover
description: Discover worker: map every issue of a task with evidence, deciding nothing.
disable-model-invocation: true
---

# task-discover

Input: `<task-dir>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session first. Your brief carries the task statement and the constraints that bind it. You run in the task worktree; commit only the `discover` unit's paths.

Map what exists and what it touches, completely; leave what to change, how to fix it, and which option is better to the plan phase.

## Steps

1. **Split the task into issues.** List every distinct problem, change, or question the task statement contains, and the repos and areas likely involved. Done when each part of the task statement maps to at least one issue.

2. **Investigate each issue** with one subagent per issue, run in parallel (the issue-investigation track in `DELEGATION.md`). Brief each one to establish:
   - **Functionality affected**: features, services, endpoints, jobs, users; entry points and callers.
   - **Security**: auth, data exposure, injection, secrets, permissions. Write `none found` only after looking.
   - **Scope**: every repo, module, and file involved, and where the boundary of the affected area lies.
   - **Evidence**: `repo/path:line` references, related MRs, commits, pipelines.

   **Code comes from local clones.** First list the repos the issues touch; use your code-search tool only to find which repos those are. Then run `py3 <task-rules>/scripts/task_git.py clone <repo-url>` for each, once, before briefing anyone, and record its `HEAD`. Subagents search those clones (`rg`, `git grep`, `git log -S`/`-G`, `git blame` at that `HEAD`) and cite `path:line@HEAD`. Your merge-request platform's tools are for what a clone doesn't hold: MRs, pipelines, issues, and repos you can't clone. For live telemetry (metrics, logs, RUM, monitors), the subagent follows the `observability` skill, from its `SKILL.md` path.

   Done when every issue has all four parts backed by evidence.

3. **Sweep for what was missed.** Run each sweep below as its own `task-sweeper` subagent, briefed with the issue list so far and a positive control (a known caller or match the sweep must find). Every new area a sweep finds becomes a new issue, investigated as in step 2:
   - **Callers and dependents:** every consumer of each affected symbol, endpoint, event, table, or config key, across all repos, not only the one that was first found.
   - **Same pattern elsewhere:** search for the same code shape, query, or misuse in other modules and repos.
   - **Data and config:** schemas, migrations, feature flags, environment config, and infra that the affected paths read or write.
   - **History:** recent MRs, commits, reverts, and incidents touching these areas, plus open MRs that would collide.
   - **Tests and docs:** existing tests, fixtures, and documentation that describe or assert the current behaviour.
   - **Fresh eyes:** one subagent gets only your brief and the issue titles, and lists what a reviewer would expect to see covered that isn't.

   Repeat the sweeps on the new issues until a full pass adds nothing. Done when the last pass of every sweep reports no new area.

4. **Write one discovery file per issue**, `discover/D<NN>-<slug>.md`, with: the title, the four parts from step 2, `## Tried and ruled out` (each query or check that failed, misled, or was retracted, with why, and every weak negative marked weak), related discoveries (ID plus one line), and `## Open questions` (what the plan phase must decide, phrased as questions, without answers). Each file stands alone. `## Needs human` holds only what blocked the discovery itself, such as missing access. Done when every issue from steps 1–3 has its file.

5. **Write `discover/COVERAGE.md`**: each sweep with what it searched (queries, repos, paths) and what it found, plus the areas deliberately not searched and why. Commit them with `task_git.py commit "$TASK_WORKTREE"`. Done when every sweep from step 3 has an entry and everything is pushed.

End with the session-result block.
