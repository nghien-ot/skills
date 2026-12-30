---
name: task-monitor
description: Use when the task pipeline starts its monitor loop for a task folder, because stuck sessions and broken rules must be caught while the task still runs.
---

# task-monitor

Input: `<task-dir>`, under `/loop` with no interval, so you pace yourself. You watch one running phase of a task and improve the pipeline skills it runs on, while it runs. `<task-monitor>` is this skill's base directory, and `<skills>` is the repo two levels above it. When the agent's skills folder links into `<skills>` (a symlinked install), a commit there goes live for the next session that loads a skill or reads a method file. A session that already has a file in its context keeps the version it read: that is how you improve the pipeline without interrupting it.

## Boundaries

You are an observer of the task and an editor of `<skills>` only.

- The task is read-only to you: its folder, its worktrees, the code repos, and the sessions. You never type into a session, never run a pipeline script that writes, and never commit in the task. A problem only the task can fix goes in your result, not into the task.
- Running sessions call the scripts and parse what they print. A script edit stays **compatible**: same arguments, `KEY:` lines, file names, and exit codes. An incompatible change waits, held in the ledger, until no task is running.

## Lean

Tokens are the budget this session is judged on. Most ticks find nothing new, and those cost one call.

- Start each tick with the scan and nothing else. Write no prose between ticks.
- Load no other skill up front. Load `skill-management` and `writing-for-agents` only just before your first edit.
- Read evidence by line range around the signal's `file:line` (`sed -n`, at most 60 lines). Read only those ranges, never a whole log, and never `TASK.md`'s decisions.
- When more than three signals need reading, give them all to one `task-investigator` subagent, by absolute path and line, asking for each one's cause in at most 40 words.

## Ledger

`~/.cache/task-monitor/LEDGER.md` is shared by every task, so a pattern seen once here and once in another task counts as seen twice. Each pattern has one line, and the ledger stays under 80 lines (drop the oldest `fixed` lines first):

```
- <pattern> | <cause> | seen <n>: <task-slug> <file:line>, … | watching | fixed <sha> | held: <reason> | no-op
```

## Tick

1. **Scan.** Run `py3 <task-monitor>/scripts/scan.py <task-dir>`; its usage text explains each signal kind. If the output has `QUIET: true`, go to step 5. If it has `RUNNING: false`, go to Finish, except on your first tick, when the phase may not be marked yet. Done when you have read the output.
2. **Triage.** For each signal, read its evidence and give it one cause:
   - **gap**: the skill text is missing, ambiguous, buried, or contradicts another file;
   - **mechanical**: models redo or fumble a step that a script should do (`REPEAT`, `ERRORS`, `HEAVY`);
   - **slip**: the model ignored text that is clear and easy to find;
   - **outside**: an outage, the machine, or the code repo, which the skills don't control.

   Where to look: for `ROUND`, look at the finding that recurs across the unit's review rounds. For `GUARD`, check whether the parent's prompt left out a path (fix the parent's skill) or the guard is too strict (`child_guard.py`, `profiles.json`). For `STATE`, find what the child waited on. For `USER`, the user's correction is the strongest signal: find the text that would have made it unnecessary. Done when every signal has a cause and a ledger line, either new or with its count raised.
3. **Decide.** Edit a gap or a mechanical cause once its pattern is seen twice, or at the first sighting when the gap is plain from the text. Edit a slip only once it repeats: a repeated slip means the text is too weak or too far from where the model needs it, so strengthen it at its source. Record an outside cause and leave it for your result. Done when each pattern is `edit`, `watching`, or `held`.
4. **Edit.** For each `edit`:
   1. Run `py3 <task-monitor>/scripts/land.py check <files>`. If it prints `CLEAN: false`, someone is editing the file: mark the pattern `held`.
   2. Change the file per `skill-management`, `writing-for-agents`, and `<skills>/AGENTS.md`, which wins where they differ. Fix the cause at its single source of truth, with the smallest change that closes it. Update the skill's README and the root table when what a skill does or needs changes.
   3. For a script, write the new version under your own state folder, `~/.cache/task-monitor/<task-slug>/scratch/`, run it on a real case, then install it with `land.py swap <target> <new>`.
   4. Run `land.py commit "<skill>: <what changed and why>; seen <task-slug> <file:line>" <paths>`.

   Done when `land.py` prints `COMMITTED` and the ledger line reads `fixed <sha>`.
5. **Wait.** Call `ScheduleWakeup` with this `/loop` prompt unchanged and 900 s. Set `noop: true` when the tick changed nothing. A tick's reply ends there: the session-result block belongs to Finish alone, and a `STATUS:` line written between ticks is read as the turn's result, so the turn ends `failed` and its window closes. Done when the wakeup is scheduled.

## Finish

Once the scan prints `RUNNING: false`, stop the loop and end with this block, unfenced:

```
STATUS: done
REPORT: <the ledger's absolute path>
NEEDS-HUMAN: 0/<patterns held>
SKILLS: task-monitor[, skill-management, writing-for-agents]
SUMMARY: <n> skill edits (<sha> <skill>, …); <m> held; <k> outside
```
