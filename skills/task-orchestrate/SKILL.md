---
name: task-orchestrate
description: Use when running a task end to end in the tracking repo, because discover, plan, and implement must each pass a user gate before the next one starts.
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
   - **discover:** the user reviews the map (the discoveries and `COVERAGE.md`) and approves the scope split in `discover/SCOPES.md`: one plan per row, each a deliverable the requester accepts on its own (usually one row per task; repos and layers are MR units inside it, `task-discover` step 7). Lead the gate message with the scope table. Their reply is `approve`, or feedback (an area missed, something to dig deeper into, or scopes to merge, split, or drop). The scope split is the only thing decided at this gate. A ticket you file for an approved scope states its acceptance criteria: the checkable conditions under which the requester accepts that deliverable.
   - **plan:** grill the user per [`GRILL.md`](GRILL.md), seeded with `plans/REPORT.md` and every discovery's `## Open questions`. The design tree's roots are the needs-human items plus the topics in `GRILL.md`. Hand fact-finding to subagents. After each round, record every settled answer under `## Decisions` as a one-line `G-<n>` per `task-rules` (Task folder), citing the needs-human item it answers, then flush the mirror and commit `TASK.md` with `logs/main.md`, so a later session can resume the grill. The grill ends at the done criterion in `GRILL.md`; every `blocking` item (the test seams included) then has its answering `G` decision.
   - **implement:** the user replies to the final report with `approve`, or feedback.

   Then:
   - **Approved as is:** no reply or grill answer changes the phase's output (for plan: every proposed `TEST-PLAN.md` and seam stands as written). Mark the phase `approved` and commit; for a security initiative's plan, run `/one-pager-security <task-dir> feedback` once more so the page reflects the settled `G` decisions, and give the user its path. Once `implement` is approved, go to step 5. Otherwise the next phase runs next, on the same branch.
   - **Changes needed:** feedback, disagreement, or a grill answer that changes `PLAN.md` or `SPEC.md` or needs writing into `TEST-PLAN.md`. Write the user's words verbatim and how you read each point to `feedback/<NN>-<phase>.md`, add its one-line `## Feedback` entry per `task-rules` (Task folder), citing any `G` IDs, and commit both. The same phase runs again in `feedback` mode. When the plan phase comes back to the gate, the grill covers only the new frontier.

   Done when exactly one phase is chosen to run.

3. **Run the phase.** Run one coordinator in the task worktree, per the `spawn-session` skill (Run a child), with `<own>` set to the absolute path of `<task-dir>` there:
   - `task_session.py run <own> phase-<phase>-<n> <task-worktree> "/loop /task-phase <task-dir> <phase> [feedback] [<handoff of the previous phase>]"`, in the background. The coordinator loops until its phase is finished;
   - mark the phase `running` in `TASK.md` and commit it with `task_git.py commit "$TASK_WORKTREE" "<message>" <task-dir>/TASK.md`. The row is what the user reads at a glance and what the monitor reads to know a phase is live; a phase left `pending` while its sessions run reads as not started;
   - once the background `run` notifies you it has returned, `task_session.py handoff <own> phase-<phase>-<n> <task-worktree> "Gate for <phase>, then the next phase or a feedback round"`. A handoff launched while that `run` is live lands in the coordinator's turn 1 and hijacks it.

   If the `Monitor` decision is `on`, run it alongside the coordinator. The monitor improves the pipeline skills while the phase runs and stops by itself once the phase and its coordinator stop running: `task_session.py run <own> monitor-<phase>-<n> <task-worktree> "/loop /task-monitor <task-dir>"`, in the background, with no handoff turn.

   `<n>` counts the runs of that phase.

   Implement runs through to merge requests with no human in between. Its blocking items (a unit stopped on a decision or a deadlock, an ambiguous MR mutation) wait for the final report.

   While a phase runs the user has nothing to do, and a long phase is silent. Each time a background `run` returns, if your last message to the user is over an hour old, send a short status — the session that is working, what it last did, and when the next update comes. It asks for nothing and opens no gate.

   Done when the coordinator's turns, and the monitor's turn if one ran, are closed out and `<phase>/REPORT.md` is committed on the task branch.

4. **Stop at the gate.** For a plan phase whose task reads as a security initiative (decide from the record), first run the one-pager as a child session: `task_session.py run <own> one-pager-security-<n> <task-worktree> "/one-pager-security <task-dir>"`, in the background, and close it out per `spawn-session`. Its open questions join the needs-human items below, and its `plans/ONE-PAGER.html` joins the message. Then mark the phase `awaiting-approval` in `TASK.md`, then commit it with `task_git.py commit "$TASK_WORKTREE" "<message>" <task-dir>/TASK.md`. Then tell the user:
   - the phase result in one line, `REPORT.html` (pointed per `task-rules` Pointing the user), and the task branch to inspect (`<task-slug>`, with the phase's commits since the previous gate);
   - for implement, the final report: every MR URL with its pipeline status, test verdict, and evidence summary, plus every code branch;
   - every needs-human item, blocking first, each with its recommendation;
   - if a monitor ran, its `SUMMARY` line: the skill edits it landed while the phase ran.

   For plan, go straight into the step 2 grill: its first round is part of this message. For discover and implement, give the reply options: `/task-orchestrate <task-dir> approve`, or `/task-orchestrate <task-dir>` followed by feedback. Also put the gate on a view, `<task-dir>/views/gate-<phase>.md` (`VIEWS.md` in `task-rules`). It shows the result line, the needs-human items, and a link to `REPORT.html`, then ends with a `gate` block whose `reply` is `approve` and whose `command` is the approve command. Serve it, post the gate through `hitl` as an `approval` (evidence: `REPORT.html`, the MR URLs, the adhd posts), start both waits, then end your turn. A reply from the page, the chat thread, or the terminal counts as the user's reply; close the others with `hitl resolve` or a page that goes quiet.

5. **Human review and finish.** List the actions still open for the user: posting MRs for human review, and approving and merging them. Take one of these only when the user's message names it. Once the user has the MRs posted (to the channel the tracking repo's rules name; ask for the channel when no rule names one):
   - for each implement unit, run a watch child in that unit's code worktree — `../<repo-name>-<task-slug>-P<NN>`, the repo the plan names: `task_session.py run <own> mr-watch-<unit>-<n> <code-worktree> "/loop /babysit-mr <task-dir> <unit> human <absolute path of the unit's latest implementation/reviews/<unit>-R<n>.md>"`, in the background. It loops until something needs the pipeline or the user. A child reads only its scope and the paths its prompt names, so when the MRs it watches or fixes sit in more than one worktree (a split branch, a merge into a sibling worktree, one child over several MRs), its prompt names every one of those worktrees by absolute path;
   - `MR: changes`: record it under `## Feedback` as `source: MR !<iid>`, citing the H-file, then go to step 3 for `implement` in `feedback` mode. When implement comes back, start a new watch;
   - `MR: approved`: tell the user, since merging stays with them, then start a new watch. When the user asks you to merge, merge a stack bottom-up in one sitting, each MR once the one below has merged and the platform has retargeted it, as it stands: never rebase or push an approved MR that the platform reports mergeable. Merge at the exact head SHA and delete the source branch (`gh pr merge --match-head-commit <head> --delete-branch`, or `glab mr merge --sha <head> --remove-source-branch`), so its dependents retarget without a push and keep their approvals;
   - `MR: merged` or `MR: closed`: that unit is closed out.

   When every MR is closed out:
   - **All merged:** mark the task `done` in `TASK.md` and commit it on the task branch. Then run `task_git.py finish <task-slug>`, which merges the task into the tracking repo's default branch and pushes it.
   - **Any MR closed unmerged:** don't run `finish`. Report which MRs were closed, and wait for the user's direction.

   Done when `finish` prints `FINISHED`, or the user has been told why it was held back.
