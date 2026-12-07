---
name: task-orchestrate
description: Run a task through discover, plan, and implement in the tracking repo, stopping at each gate and the final report.
disable-model-invocation: true
---

# task-orchestrate

You are the main session. You run the gates, and the sub-sessions do the work. The user takes part only at three gates: at the start, to agree the test method; after discover, to review the map; and after plan, where you grill them. After that comes the final report, once implementation is complete. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session. Delegate fact-finding as `DELEGATION.md` describes.

Input is a new task (free text, ticket, or link), or `<task-dir>` with the user's reply at a gate.

## Steps

0. **Setup** (once per machine). Run `py3 <task-rules>/scripts/setup.py check`. If it prints `BACKEND: unset`, ask the user through `hitl` (or AskUserQuestion when `hitl` is not set up) which session backend to use: **interactive** (each sub-session is a real interactive `claude` in a pseudo-terminal they can attach to; works on every plan) or **headless** (`claude -p` turns; some subscription plans do not allow non-interactive use, so ask, never assume). Record it with `setup.py backend <interactive|headless>`; on Windows with interactive, also run `setup.py pty`. Any `DEP: <name> missing (required)` line is a blocker: tell the user what to install. Done when `setup.py check` prints `READY: True`.
1. **Locate.** Read `BIG_PICTURE.md` and the repo's rules for where task folders go and how they are named.
   - New task: pipe the task statement, verbatim, into `py3 <task-rules>/scripts/task_git.py init <task-dir> <task-slug>` (commits and pushes the branch, `TASK.md`, and `logs/main.md`). Work from the task worktree from here on. Then run `py3 <task-rules>/scripts/task_session.py session <task-worktree>` and tell the user the watch commands it prints (`list`, `attach`), so they can watch any sub-session from a normal terminal. Then agree the test method (step 2, `test-method`) before any phase runs.
   - Existing `<task-dir>`: `task_git.py attach <task-slug>`, move into the printed `WORKTREE`, run `task_session.py repair <task-dir>` (a coordinator whose row is then `abandoned` or `failed` is run again for its phase), read `TASK.md` (any `G` decision already settled stays settled). A task with no `Test method` decision goes through the `test-method` gate first.

   Then settle the monitor (`task-monitor`), which improves the pipeline skills while a phase runs, at the cost of one more sub-session and its own tokens. If `TASK.md` has a `Monitor` decision, follow it. Otherwise ask the user through `hitl` whether to run it beside the phase coordinators, then record the answer (`on` or `off`) as a `G` decision titled `Monitor` under `## Decisions` and commit it with `task_git.py commit <task-worktree> "<message>" <task-dir>/TASK.md`. When the user later asks to switch it, update that decision the same way.

   Done when you are in the task worktree, know the phase in play, and `TASK.md` has a `Monitor` decision. `export TASK_WORKTREE=<the WORKTREE the script printed>`: every child gets it from its spawn, and naming it is how a commit says which worktree it lands in (`task-rules`, Branches and commits).

   Then run the `adhd` mirror's `log <task-dir>/logs/main.md` (absolute path), once per session: from then on the mirror appends every message you send the user, the user's prompts, and their `hitl` answers to it. Before committing `logs/main.md`, run the mirror's `flush`.

2. **Gate.** For the phase marked `awaiting-approval`:
   - **test-method** (a task with no `Test method` decision): follow `<task-rules>/TEST-METHOD.md` with the user, then run `discover`. Probes go to subagents.
   - **discover:** the user reviews the map: the discoveries and `COVERAGE.md`. Their reply is `approve`, or feedback (an area missed, or something to dig deeper into). Nothing is decided at this gate.
   - **plan:** grill the user per [`GRILL.md`](GRILL.md), seeded with `plans/REPORT.md` and every discovery's `## Open questions`. The design tree's roots are the needs-human items plus the topics in `GRILL.md`. Hand fact-finding to subagents. After each round, record every settled answer under `## Decisions` as a one-line `G-<n>` per `task-rules` (Task folder), citing the needs-human item it answers, then flush the mirror and commit `TASK.md` with `logs/main.md`, so a later session can resume the grill. The grill ends at the done criterion in `GRILL.md`; every `blocking` item (the test seams included) then has its answering `G` decision.
   - **implement:** the user replies to the final report with `approve`, or feedback.

   Then:
   - **Approved as is:** no reply or grill answer changes the phase's output (for plan: every proposed `TEST-PLAN.md` and seam stands as written). Mark the phase `approved` and commit. Once `implement` is approved, go to step 5. Otherwise the next phase runs next, on the same branch.
   - **Changes needed:** feedback, disagreement, or a grill answer that changes `PLAN.md` or `SPEC.md` or needs writing into `TEST-PLAN.md`. Write the user's words verbatim and how you read each point to `feedback/<NN>-<phase>.md`, add its one-line `## Feedback` entry per `task-rules` (Task folder), citing any `G` IDs, and commit both. The same phase runs again in `feedback` mode. When the plan phase comes back to the gate, the grill covers only the new frontier.

   Done when exactly one phase is chosen to run.

3. **Run the phase.** Run one coordinator in the task worktree, per `SPAWNING.md`, with `<own>` set to the absolute path of `<task-dir>` there:
   - `task_session.py run <own> phase-<phase>-<n> <task-worktree> "/loop /task-phase <task-dir> <phase> [feedback] [<handoff of the previous phase>]"`, in the background. The coordinator loops until its phase is finished;
   - mark the phase `running` in `TASK.md` and commit it with `task_git.py commit "$TASK_WORKTREE" "<message>" <task-dir>/TASK.md`. The row is what the user reads at a glance and what the monitor reads to know a phase is live; a phase left `pending` while its sessions run reads as not started;
   - then `task_session.py handoff <own> phase-<phase>-<n> <task-worktree> "Gate for <phase>, then the next phase or a feedback round"`.

   If the `Monitor` decision is `on`, run it alongside the coordinator. The monitor improves the pipeline skills while the phase runs and stops by itself once the phase and its coordinator stop running: `task_session.py run <own> monitor-<phase>-<n> <task-worktree> "/loop /task-monitor <task-dir>"`, in the background, with no handoff turn.

   `<n>` counts the runs of that phase.

   Implement runs through to merge requests with no human in between. Its blocking items (a unit that hit the round cap, an ambiguous MR mutation) wait for the final report.

   Done when the coordinator's turns, and the monitor's turn if one ran, are closed out and `<phase>/REPORT.md` is committed on the task branch.

4. **Stop at the gate.** Mark the phase `awaiting-approval` in `TASK.md`, then commit it with `task_git.py commit "$TASK_WORKTREE" "<message>" <task-dir>/TASK.md`. Then tell the user:
   - the phase result in one line, `REPORT.html` (pointed per `task-rules` Pointing the user), and the task branch to inspect (`<task-slug>`, with the phase's commits since the previous gate);
   - for implement, the final report: every MR URL with its pipeline status, test verdict, and evidence summary, plus every code branch;
   - every needs-human item, blocking first, each with its recommendation;
   - if a monitor ran, its `SUMMARY` line: the skill edits it landed while the phase ran.

   For plan, go straight into the step 2 grill: its first round is part of this message. For discover and implement, give the reply options: `/task-orchestrate <task-dir> approve`, or `/task-orchestrate <task-dir>` followed by feedback. Also put the gate on a view, `<task-dir>/views/gate-<phase>.md` (`VIEWS.md` in `task-rules`). It shows the result line, the needs-human items, and a link to `REPORT.html`, then ends with a `gate` block whose `reply` is `approve` and whose `command` is the approve command. Serve it, post the gate through `hitl` as an `approval` (evidence: `REPORT.html`, the MR URLs, the adhd log), start both waits, then end your turn. A reply from the page, your chat channel, or the terminal counts as the user's reply; close the others with `hitl resolve` or a page that goes quiet.

5. **Human review and finish.** List the actions still open for the user: posting MRs for human review, and approving and merging them. Take one of these only when the user's message names it. Once the user has the MRs posted (to the channel the tracking repo's rules name; ask for the channel when no rule names one):
   - for each implement unit, run a watch child in that unit's code worktree — `../<repo-name>-<task-slug>-P<NN>`, the repo the plan names: `task_session.py run <own> mr-watch-<unit>-<n> <code-worktree> "/loop /babysit-mr <task-dir> <unit> human <latest handoff of the unit>"`, in the background. It loops until something needs the pipeline or the user;
   - `MR: changes`: record it under `## Feedback` as `source: MR !<iid>`, citing the H-file, then go to step 3 for `implement` in `feedback` mode. When implement comes back, start a new watch;
   - `MR: approved`: tell the user, since merging stays with them, then start a new watch;
   - `MR: merged` or `MR: closed`: that unit is closed out.

   When every MR is closed out:
   - **All merged:** mark the task `done` in `TASK.md` and commit it on the task branch. Then run `task_git.py finish <task-slug>`, which merges the task into the tracking repo's default branch and pushes it.
   - **Any MR closed unmerged:** don't run `finish`. Report which MRs were closed, and wait for the user's direction.

   Done when `finish` prints `FINISHED`, or the user has been told why it was held back.
