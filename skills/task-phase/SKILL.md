---
name: task-phase
description: Task-pipeline phase coordinator. Use only when a `/loop` prompt or the task-orchestrate skill names it, with a task folder and a phase.
---

# task-phase

Input: `<task-dir> <phase> [feedback] [<handoff-path>]`, run under `/loop` (see Pacing). Load the `task-rules` skill, then the skills its Skills by stage table lists for this session. Your brief carries the task statement, the phase's status, and the decisions you gate on; read the handoff when one is passed.

You coordinate; every unit of work runs in its own sub-sessions. You run in the task worktree, on the task branch. `<own>` is the absolute path of `<task-dir>/<phase-folder>`. Sessions run through `py3 <task-rules>/scripts/task_session.py`, and git through `py3 <task-rules>/scripts/task_git.py`.

## Pacing

You run under `/loop`, waiting as `SPAWNING.md` describes for a spawned session (`task_session.py wait-any <own>` between iterations). Each iteration, after `repair` and reading `SESSIONS.md`, close out the finished turns, then start every step of the loop below that is now due. Never end a turn to wait: no `ScheduleWakeup`, no "waiting" reply. An idle prompt closes the session as `failed` and the wakeup never fires. Block in the foreground with `wait-any`. End with the session-result block only at Finish.

## Units

| Phase | Units | Worker prompt |
|-------|-------|---------------|
| discover | one: `discover` | 1. `/task-discover <task-dir>` |
| plan | `plan-P<NN>`, one per `discover/D<NN>-*.md` | 1. `/task-plan <task-dir> D<NN>` |
| implement | `implement-P<NN>`, one per spec, skipping any plan with a `blocking` item that no `G` decision in `TASK.md` answers | 1. `/task-implement <task-dir> P<NN>` |

When a unit starts, run `task_git.py unit-base "$TASK_WORKTREE" <unit>` (a no-op for a unit reopened by feedback, which keeps its tag). Every session commits only its unit's paths (table in `task-rules`). Units run in parallel, except that an `implement` unit starts once every unit it depends on (per `plans/REPORT.md`) is closed; it then stacks on their code branches (stacking rule in `task-rules`).

## Scope

You declare a **scope** for every child you spawn — the directory it runs in, and the only thing the spawn follows from it (`SPAWNING.md`). Before first spawning into a code repo, record its type with the `repo-type` skill, so no session works it out twice.

- **implement:** the unit's code worktree, `../<repo-name>-<task-slug>-P<NN>`, so the child starts inside the repo it is changing. The unit's round-1 work child is the exception: it is what opens the worktree, so it runs in the task worktree, and every step after it — receive-review, review, test, raise-mr, babysit — runs in the code worktree. A spec touching several repos still gets one scope: the primary repo the plan names. When the round's fixes live in another worktree of the unit (an MR unit's `<NN>b` worktree, a sibling repo), write that worktree's absolute path into the child's prompt: the guard hands a child only its scope and the paths its prompt names.
- **every other unit:** the task worktree.

The scope is always named explicitly, so the task worktree is passed as the scope rather than left out.

The guard hands a child the literal paths its prompt names, plus the paths inside every handoff the prompt names. Name every file or folder the child must read as an exact absolute path, never a glob (`D16-*.md`) or a description ("the toolings clone"): the format sibling for a discovery, a code clone outside the scope, a system folder a test must inspect (the agent's own session store). A path named only inside another file the child reads is not handed, so each round's handoff repeats the read clone a plan unit checks cites against, the unit's own discovery file, whose number need not match the unit's (`plan-P08` may plan `D10-*.md`), and every discovery the unit's plan or spec cites normatively (an implement child was refused the sibling `D07-*.md` its own spec called normative). A path left out ends the child `blocked`.

## The loop

For each unit, rounds `r = 1, 2, 3`. The cap is 3 review rounds, which allows 2 fix attempts; a unit that still fails its third review goes to a human rather than looping again.

Each step below runs as its own child (`<unit>-<step>-R<r>`, e.g. `plan-P01-review-R2`): `task_session.py run <own> <child> <scope> "<prompt>"` in the background, with the scope its unit's row in Scope names. Then `task_session.py handoff <own> <child> <scope> "<next step> <unit> round <r>"` runs the handoff turn, and the printed `HANDOFF-COPY` path is passed to the next step. A step that sends the unit back passes its own output file as the `<findings-path>` for round `r+1`.

1. **Work.** Round 1 of a fresh phase runs the worker prompt from the table. Any later round, and round 1 in `feedback` mode, runs `/receive-review <task-dir> <unit> <findings-path> <handoff-path>` instead. When the unit's plan depends on a spec in the same repo, append that spec's code branch (`<task-slug>/P<NN>-<slug>`) to the implement prompt, so the worker passes it as `<from-ref>` without reading the dependency's record, which its guard denies. Done when the worker's result is closed out and its handoff copied.
2. **Review.** Run `/review-change <task-dir> <unit> <r> <handoff-path>`. A `changes` verdict sends the unit back with its review file. Done when the verdict is read.
3. **Test** (implement only). Run `/test-change <task-dir> <unit> <r> <handoff-path>`. A `fail` verdict sends the unit back with its test file. Done when the verdict is read.
4. **Raise the MR** (implement only). Run `/raise-mr <task-dir> <unit> <r> <handoff-path>`. A `changes` outcome sends the unit back with its MR file. Done when the outcome is read.
5. **Babysit** (implement only). Run `/loop /babysit-mr <task-dir> <unit> <r> <handoff-path>`, so the session iterates until the MR settles. A `changes` outcome sends the unit back with its ledger file. Done when the outcome is read.
6. **Close.** The unit is closed when the last step for its phase passes: review `satisfied` for discover and plan, babysit `clean` for implement. Its commits are already on the task branch.

After round 3 with no pass on the last step (a unit reopened by feedback counts its rounds from the feedback round, so the cap is 3 rounds after each feedback, not round 3 of the numbering), the unit stops looping. Keep its work as it stands, and raise one `blocking` needs-human item. The item names the open findings and gives the worker's position and the reviewer's (or the tester's, or the pipeline's) in one line each.

A round counts as run only when its files exist: a fix round needs a commit touching the unit's files and a `## Response` in the review file it answered; a review round needs a new `<unit>-R<n>.md`. An extra round (a G-decision's standing rule, or one asked in feedback) is a normal round: it answers the unit's latest review file that has no `## Response`, and when that file already has one, the next step is the review round, not another fix. Before the result block says a round ran, check `git log` and `ls <phase>/reviews/` for those files; a round without them is reported as not run.

Done when every unit is closed.

## Feedback mode

The user rejected or commented on this phase at the gate (or, for implement, on the final report). Their feedback is the latest `FEEDBACK` line in your brief, and the `feedback/` file it points to (listed in `READS`). Map each feedback point to the units it touches. A point that needs a new unit (for example, a missed discovery) adds one, and that unit starts at round 1 with its worker prompt. The `/task-*` worker skills cannot be called by a child with the Skill tool, only run as the first line of its prompt, so never fold the discovery and the plan into one free-text brief: a child told to write `discover/D<NN>-*.md` and then plan it ends `blocked`, asking the user to run `/task-plan`. Run a discovery child first (free text, the `task-discover` discovery-file format, commit only that file), then start the unit's work child with the prompt `/task-plan <task-dir> D<NN>` and nothing after it: prose appended to the line stops the slash command expanding, and the child ends `blocked` asking the user to run it. Put the rest of the brief (feedback file, sibling plans to read) in the discovery file or the handoff. Each touched unit continues its round numbering, with the work step pointed at that `feedback/` file. The user's points are requirements. For plan units, grill answers that change the testing go into the unit's `TEST-PLAN.md`, and answers that change the approach go into `PLAN.md` and `SPEC.md`. The loop then runs as above.

Feedback recorded with `source: MR !<iid>` comes from the human-review watch. Its comments were already classified, and its H-file holds the findings. The unit restarts at the work step with that H-file as `<findings-path>`. These are reviewer findings, not user requirements.

## Finish

1. Write `<phase>/REPORT.md` per `<task-rules>/REPORTS.md`: verdict and number tiles first, a units table with a key finding per unit, one collapsed detail block (tables) per unit, a short tail of tables, and the phase's additions. Render and check `REPORT.html` with the scripts it names. Done when its done criterion holds. Then commit `<own>` (report, `SESSIONS.md`, `logs/`, `handoffs/`) with `task_git.py commit "$TASK_WORKTREE"`.
2. Run `task_git.py cleanup <task-slug>`. Commit each `UNTRACKED` file that is a record (a log, handoff, or result) and move the rest to `.tmp/scratch/` before you run it again. List every `STRAY` as an advisory needs-human item in the report, and commit again if that changed it. Done when cleanup prints no `UNTRACKED`.
3. End your last reply with the session-result block (`STATUS:`, `REPORT: <phase>/REPORT.md`, `NEEDS-HUMAN:`, `SKILLS:`, `SUMMARY:` lines), after any prose summary: a reply that ends on prose alone leaves the turn stalled until the stall timer marks it `blocked`. The orchestrator then resumes you with a handoff turn for the next phase.

Done when the task branch holds every unit's work and the report, everything is pushed, and `git status` is clean.
