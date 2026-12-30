---
name: task-phase
description: Use when the task pipeline starts a phase for a task folder, because each unit must loop through its roles until it passes. Coordinates sub-sessions only.
---

# task-phase

Input: `<task-dir> <phase> [feedback] [<handoff-path>]`, run under `/loop` (see Pacing). Load the `task-rules` skill, then the skills its Skills by stage table lists for this session. Your brief carries the task statement, the phase's status, and the decisions you gate on; read the handoff when one is passed.

You coordinate; every unit of work runs in its own sub-sessions. Never open a child's code worktree or evidence files yourself to check them, even read-only: the guard refuses it, so brief a child to check and report. You run in the task worktree, on the task branch. `<own>` is the absolute path of `<task-dir>/<phase-folder>`. Sessions run through `py3 <task-rules>/scripts/task_session.py`, and git through `py3 <task-rules>/scripts/task_git.py`.

## Pacing

You run under `/loop`, waiting as the `spawn-session` skill describes for a spawned session (`task_session.py wait-any <own>` between iterations). Each iteration, after `repair` and reading `SESSIONS.md`, close out the finished turns, then start every step of the loop below that is now due. Never end a turn to wait: no `ScheduleWakeup`, no "waiting" reply. An idle prompt closes the session as `failed` and the wakeup never fires. Block in the foreground with `wait-any`. End with the session-result block only at Finish.

## Units

| Phase | Units | Worker prompt |
|-------|-------|---------------|
| discover | one: `discover` | 1. `/task-discover <task-dir>` |
| plan | `plan-P<NN>`, one per scope row in `discover/SCOPES.md` (a task without one: one per `discover/D<NN>-*.md`, prompt `D<NN>`) | 1. `/task-plan <task-dir> P<NN>` |
| implement | `implement-P<NN>`, one per spec, shipping every MR its `## MR units` lists, skipping any plan with a `blocking` item that no `G` decision in `TASK.md` answers | 1. `/task-implement <task-dir> P<NN>` |

When a unit starts, run `task_git.py unit-base "$TASK_WORKTREE" <unit>` (a no-op for a unit reopened by feedback, which keeps its tag). Every session commits only its unit's paths (table in `task-rules`). Units run in parallel, except that an `implement` unit starts once every unit it depends on (per `plans/REPORT.md`) has a `satisfied` review, without waiting for that unit's babysit or merge; it then stacks on their code branches (stacking rule in `task-rules`).

## Scope

You declare a **scope** for every child you spawn — the directory it runs in, and the only thing the spawn follows from it (`spawn-session`). Before first spawning into a code repo, record its type with the `repo-type` skill, so the child comes up on that repo's toolchain.

- **implement:** the unit's code worktree, `../<repo-name>-<task-slug>-P<NN>`, so the child starts inside the repo it is changing. The unit's work child is the exception: its round 1 opens the worktree, so it runs in the task worktree for the whole scope and is handed the code worktrees by path from round 2 on; every other role — test, review, raise-mr, babysit — runs in the code worktree. A spec touching several repos still gets one scope: the primary repo the plan names. A scope that ships several MRs has one worktree per `## MR units` row (`-P<NN>`, `-P<NN>b`, …, possibly in sibling repos). Every implement prompt after round 1's work — fix rounds, test, review, raise-mr, babysit, the human-review watch — names every one of those worktrees' absolute paths: the guard hands a child only its scope and the paths its prompt names, and a path carried only in a result file is not handed.
- **every other unit:** the task worktree.

The scope is always named explicitly, so the task worktree is passed as the scope rather than left out.

The guard hands a child the literal paths its prompt names, plus the paths inside every handoff the prompt names. Name every file or folder the child must read as an exact absolute path, never a glob (`D16-*.md`) or a description ("the toolings clone"): the format sibling for a discovery, a code clone outside the scope, a system folder a test must inspect (`~/.claude/sessions`), the task folder's `PROOF-OF-LIFE.md` for every child that starts or drives the app. A path named only inside another file the child reads is not handed, so each round's prompt repeats the read clone a plan unit checks cites against, the unit's own discovery file, whose number need not match the unit's (`plan-P08` may plan `D10-*.md`), and every discovery the unit's plan or spec cites normatively, for implement units too. A path left out ends the child `blocked`.

## The loop

For each unit, rounds `r = 1, 2, 3, …` with no round cap: the unit loops until its last step passes, or until it reaches a blocking decision only the user can make.

Each phase runs these steps, in this order:

| Phase | Steps |
|-------|-------|
| discover | work |
| plan | work, review |
| implement | work, test, raise MR, review, babysit |

Discover has no review: the user judges its map and scope split at the discover gate. Implement tests before review, so the reviewer reads a change already proved to work, and a failing change goes straight back to work. It raises each MR as a draft before review, so the reviewer reads each MR's own diff exactly as the platform shows it, one small MR at a time; the MR leaves draft only when babysit is `clean`.

**Scope roles.** Each step of a unit is one long-lived child for the whole scope, named `<unit>-<step>` with no round: `implement-P01-work`, `-test`, `-mr`, `-review`, `-babysit`; `plan-P01-work`, `-review`. Every round resumes the same session, so the worker that wrote the unit fixes it, the tester and reviewer read only what changed since their last turn, and the babysitter keeps its ledger in mind. These roles never reset and write no handoff. Run each step with `task_session.py run <own> <child> <scope> "<prompt>"` in the background, with the scope its unit's row in Scope names, and name in the prompt every file the step reads: the result file, the latest test, review, MR, and ledger files, the code worktrees.

**Routing.** The work role is the only one that changes the unit, and the review role is the only one that rules on an opinion. A fact goes straight to work; anything else goes to review first, and only what it accepts reaches work:

| Output | Goes to |
|--------|---------|
| review `changes` | work, with the review file |
| test `fail`: a failing suite or evidence pair | work, with the test file |
| a test file's notes that are not failures | review, in its next round |
| raise-mr `changes` | test when HEAD is past the tested SHA; otherwise work, with the MR file |
| raise-mr `raised` | review |
| babysit `changes`: a rebase conflict or failing application CI | work, with the ledger |
| babysit `changes`: a rebase whose evidence did not carry over (`rerun test-change …` in the ledger) | test, with the ledger |
| babysit `changes`: review threads (the automated reviewer, people, bots), or a human-review H-file | review, which rules on each; it lists the ones it accepts as findings in its review file, and returns `satisfied` when it rejects them all |
| user feedback at a gate or on the report | work, with the `feedback/` file |

1. **Work.** Round 1 of a fresh phase runs the worker prompt from the table. Any later round, and round 1 in `feedback` mode, runs `Round <r>: fix <findings-path> per <task-rules>/FIX.md`, naming the code worktrees for implement. When the unit's plan depends on a spec in the same repo, append the code branch of the dependency's MR that holds the contract (the MR its `## MR units` row or `## Depends on` names; by default its last MR, e.g. `<task-slug>/P01b-<slug>`) to the implement prompt, so the worker passes it as `<from-ref>` without reading the dependency's record, which its guard denies. Done when the worker's result is closed out.
2. **Test** (implement only). Run `/test-change <task-dir> <unit> <r>`. Done when the verdict is read.
3. **Raise the MR** (implement only). Run `/raise-mr <task-dir> <unit> <r>`: round 1 opens each MR as a draft, later rounds push the fix and refresh the description. Done when the outcome is read.
4. **Review** (plan and implement). Run `/review-change <task-dir> <unit> <r>`, followed by the path of every file holding points that wait for its ruling (a ledger or H-file with threads, a test file with notes). For implement, name the latest MR file too: the reviewer reads each draft MR's diff. A fixed change is tested and its MR updated again before the next review. Done when the verdict is read.
5. **Babysit** (implement only). Run `/loop /babysit-mr <task-dir> <unit> <r>`, followed by the latest review file when it ruled on this MR's threads, so the babysitter replies on each with the ruling. Done when the outcome is read.
6. **Close.** The unit is closed when the last step for its phase passes: the work step's result for discover, review `satisfied` for plan, babysit `clean` for implement. Its commits are already on the task branch.

A unit stops looping before it passes only on a blocking user decision:

- a finding that needs a choice the record does not settle (scope, an approach, a seam, a destructive or outward-facing action, access you lack);
- a deadlock: a finding the worker disputed twice and the reviewer kept both times (`FIX.md`), so only the user can rule.

A finding the worker can fix is never a reason to stop, however many rounds it takes. When a unit stops, keep its work as it stands and raise one `blocking` needs-human item that names the open findings and gives the worker's position and the reviewer's (or the tester's, or the pipeline's) in one line each.

A round counts as run only when its files exist: a fix round needs a commit touching the unit's files and a `## Response` in the findings file it answered (a review, test, MR or ledger file); a review round needs a new `<unit>-R<n>.md`. An extra round (a G-decision's standing rule, or one asked in feedback) is a normal round: it answers the unit's latest review file that has no `## Response`, and when that file already has one, the next step is the review round, not another fix. Before the result block says a round ran, check `git log` and `ls <phase>/reviews/` for those files; a round without them is reported as not run.

Done when every unit is closed.

## Feedback mode

The user rejected or commented on this phase at the gate (or, for implement, on the final report). Their feedback is the latest `FEEDBACK` line in your brief, and the `feedback/` file it points to (listed in `READS`). Map each feedback point to the units it touches. A point that needs a new unit (for example, a missed discovery) adds one, and that unit starts at round 1 with its worker prompt. The `/task-*` worker skills cannot be called by a child with the Skill tool, only run as the first line of its prompt, so never fold the discovery and the plan into one free-text brief: a child told to write `discover/D<NN>-*.md` and then plan it ends `blocked`, asking the user to run `/task-plan`. Run a discovery child first (free text, the `task-discover` discovery-file format, commit only that file and its row in `discover/SCOPES.md`), then start the unit's work child with the prompt `/task-plan <task-dir> P<NN>` and nothing after it: prose appended to the line stops the slash command expanding, and the child ends `blocked` asking the user to run it. Put the rest of the brief (feedback file, sibling plans to read) in the discovery file, or in the unit's next fix-round prompt. Each touched unit continues its round numbering, with the work step pointed at that `feedback/` file. The user's points are requirements. For plan units, grill answers that change the testing go into the unit's `TEST-PLAN.md`, and answers that change the approach go into `PLAN.md` and `SPEC.md`. The loop then runs as above.

A point that changes the scope split edits `discover/SCOPES.md` first, in the discovery child: a merged scope keeps the lower `P<NN>` and the other unit closes as `merged into P<NN>`; a dropped scope moves to `## Not in scope` and its unit closes as `dropped`; an edited row restarts its unit at the work step. No file may end up in two rows.

Feedback recorded with `source: MR !<iid>` comes from the human-review watch. Its H-file holds the threads, unruled. The unit restarts at the review step with that H-file, and work fixes what the reviewer accepts. These are review comments, not user requirements.

## Finish

1. Write `<phase>/REPORT.md` per `<task-rules>/REPORTS.md`: verdict and number tiles first, a units table with a key finding per unit, one collapsed detail block (tables) per unit, a short tail of tables, and the phase's additions. Render and check `REPORT.html` with the scripts it names. Done when its done criterion holds. Then commit `<own>` (report, `SESSIONS.md`, `logs/`, `handoffs/`) with `task_git.py commit "$TASK_WORKTREE"`.
2. Run `task_git.py cleanup <task-slug>` in the foreground and read its output directly: it empties `.tmp/`, so output redirected into `.tmp/scratch/` is deleted with it. Commit each `UNTRACKED` file that is a record (a log, handoff, or result) and move the rest to `.tmp/scratch/` before you run it again. List every `STRAY` as an advisory needs-human item in the report, and commit again if that changed it. Done when cleanup prints no `UNTRACKED`.
3. End your last reply with the session-result block (`STATUS:`, `REPORT: <phase>/REPORT.md`, `NEEDS-HUMAN:`, `SKILLS:`, `SUMMARY:` lines), after any prose summary: a reply that ends on prose alone leaves the turn stalled until the stall timer marks it `blocked`. The orchestrator then resumes you with a handoff turn for the next phase.

Done when the task branch holds every unit's work and the report, everything is pushed, and `git status` is clean.
