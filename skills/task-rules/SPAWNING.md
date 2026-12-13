# Spawning and tracking sub-sessions

A sub-session is a separate, real Claude Code session with its own context, so it can run its own subagents. Each one runs on the session backend chosen at setup (`setup.py backend`): **interactive**, a real `claude` session in a pseudo-terminal the user can attach to and type into, or **headless**, one `claude -p` turn at a time, for plans that allow non-interactive use. The parent spawns it, tracks it, waits for it, and closes it out. Every child is accounted for. `py3 <task-rules>/scripts/task_session.py` does the mechanics. `<own>` is the absolute path of the folder you own: `<task-dir>` for the orchestrator, `<task-dir>/<phase>` for a coordinator, and `<task-dir>/<phase>/offload/<unit>` for any session's offloads (`DELEGATION.md`, Offload).

## Scope

Every child carries a **scope**: the directory it runs in, declared by the parent, used for nothing else. Nothing else about the spawn follows from it — not its permissions, not its prompt.

- The child that writes a repo's code gets that repo's **code worktree** (`../<repo-name>-<task-slug>-P<NN>`). This is the point of the scope: the session starts inside the repo it is changing, with that repo's `CLAUDE.md`, its `.claude/skills/`, and its conventions, instead of the tracking repo's.
- Everything else — coordinators, discover, plan — gets the **task worktree**. A scope wider than one repo is the task worktree too.
- The script refuses a scope that does not exist, is not inside a git worktree, or lies outside the workspace, so a child never runs somewhere unintended.

Before declaring a scope that is a code worktree, make sure its repo is recorded (the `repo-type` skill); a session spawned into an unrecorded repo runs in the ambient shell and says so.

## The child's context

A child is a function call. Its input is its profile, its prompt, and the paths the parent handed it; the parent's conversation stays with the parent. Everything below is fixed by the child's name, so a parent declares a child and nothing else.

- **Profile** (`profiles.json`): `work`, `review`, `test`, `raise-mr`, `babysit`, `coordinator`, `orchestrator`, `monitor`, `offload`. It names the brief and the narrative the child may not read.
- **Model**: every child runs `claude`. `TASK_CLAUDE_MODEL` sets the model it runs with (optional); `task_session.py route <child>` prints what a name resolves to.
- **Brief**, injected at SessionStart by `hook_brief.py`. A `unit` brief carries the task statement and the `G` decisions that bind that unit; a `phase` brief carries the phase, its units, and the decisions it gates on.
- **Agent types** (`agents.json`, passed with `--agents`): every child can spawn the `task-*` agent types `DELEGATION.md` names, each with its own model and tools. A subagent runs on its parent's model.
- **Guard** (`child_guard.py`), a PreToolUse hook on Read, Grep, Glob, and Bash. The child reads its scope, the task worktree minus other tasks' folders, its own unit's paths in the tracking folder, the paths named in any prompt it was given, and the clones and worktrees it created with `task_git.py`; its subagents read only the paths named in their own brief. Method and skill files stay open to all.
- **Reset.** Before a plain turn, `task_session.py` reads the child's context from its transcript and, past `TASK_RESET_TOKENS` (default 120000), starts a fresh session instead of resuming. Handoff and retry turns always resume. The state is on disk, so a fresh session continues from `SESSIONS.md`, `TASK.md`, and the phase report.

A parent hands a child a fact as an absolute path in the prompt; that path, and everything under it, is the child's input. Before briefing, list what the step must read beyond its scope: the code clone, the repo rule files, and each earlier unit's plan or discovery file the step builds on. Name each as an absolute path in the prompt, or read it yourself and pass the facts as a file. A child sent without them blocks on a guard refusal and writes nothing.

## Run a turn

```sh
py3 <task-rules>/scripts/task_session.py run <own> <child> <scope> "<prompt>"
```

Launch it with the Bash tool's `run_in_background`; its exit is the notification. When you do redirect its output (`nohup … > file &`), the file goes in `$TASK_WORKTREE/.tmp/scratch/`, never in a phase folder. Each step of a unit and round gets its own `<child>` name, such as `plan-P01-work-R1` or `plan-P01-review-R2`. Running the same `<child>` again resumes that session for its next turn, with its context intact.

The script:
- starts the child on the configured backend, under the task's session name (the task worktree's name), so every child of a task is listed by `task_session.py list` and watchable with `task_session.py attach`, with `--permission-mode bypassPermissions --add-dir <task worktree>` (`TASK_PERMISSION_MODE` overrides). Interactive: it accepts the folder-trust prompt, waits for the session to be ready, then pastes the prompt in. Headless: it passes the prompt on stdin;
- cds into the scope and starts the child there;
- starts the child in the ambient shell, wrapping it with `$TASK_SHELL -c` when `TASK_SHELL` is set (optional), so a repo's toolchain is available without the child inheriting the parent's shell; then runs `claude` with the model the child's name resolves to, so the pipeline keeps choosing the model. `TASK_CLAUDE_MODEL` overrides it;
- detects the end of the turn through a `Stop` hook, and takes the reply from it;
- keeps the readable transcript `<own>/logs/<child>.<turn>.md` current while the turn runs, and regenerates `<own>/SESSIONS.md`;
- ends a turn as `blocked` when its transcript shows no activity for `TASK_STALL_MINUTES` (default 20), for example when the child waits on a question or a permission prompt, and, on the interactive backend, leaves it running for a human to answer;
- treats a stop as a pause while the child still has background work running (shells, subagents) and has not reported `done` or `failed`;
- resumes the session for the child's next turn, or reuses the live one when it is still running (a `blocked` interactive child);
- retries a failed turn once with "continue", and a rate-limited turn up to 5 times with a growing wait;
- terminates a child once its turn ends `done` or `failed` (closing its window ends that claude; its next turn resumes the session in a new window), and keeps a `blocked` child's window open for a human;
- caps concurrent children at `TASK_MAX_PARALLEL` (default 4) per `<own>`, and `TASK_MAX_WINDOWS` (default 8) per task.

It prints `CHILD`, `TURN`, `STATE`, `EXIT`, `SCOPE`, `PLAN`, `LOG`, `ATTACH`, the child's result lines (`STATUS`, `REPORT`, `NEEDS-HUMAN`, `SKILLS`, `SUMMARY`, `VERDICT`, `MR`, `HANDOFF`), and `ERR` for a failed turn.

## Hand off

Context passes between sessions as a handoff. The parent runs `task_session.py handoff`, which resumes the finishing session for one more turn. In that turn, the session writes a handoff document, within the `task-rules` loop-document cap, so a fresh session can continue the work:

- what was done and its current state, tailored to what the next session will do;
- open threads, and the working assumptions behind them;
- pointers to the artifacts (files, branches, commits, MR URLs) instead of their content;
- the files and task-rules references the next session should read first, and the absolute path of every read-only clone it checks cites or code against (the child guard allows only paths its prompt or a handed handoff names);
- secrets redacted.

```sh
py3 <task-rules>/scripts/task_session.py handoff <own> <child> <scope> "<what the next session does>"
```

The document is saved to `<own>/handoffs/<child>.<turn>.md`. The script prints `HANDOFF-COPY: <path>`; pass that path to the next session's prompt.

## Wait and close out

How you wait depends on where you run:
- **In the user's own session** (the orchestrator): launch `run` in the background and act on its completion notification.
- **In a spawned session** (a coordinator, or any session that spawns children): block on `task_session.py wait-any <own>` between iterations; it returns as soon as a child turn ends (`ENDED`), when none runs (`NONE-RUNNING`), or after its timeout (`TIMEOUT`, exit 3). This works on both backends. On the interactive backend a coordinator under `/loop` also has a Stop hook (`task_session.py await <own>`, `asyncRewake`) as a backstop, waking it with "Child turns ended under …" for a turn still unnoticed after 30 s; there, schedule the next wake-up 1800 s out while children run, and 1200–1800 s while waiting on people. Every iteration, woken or scheduled, starts with `repair`, which marks the ended turns noticed so the hook wakes you only for newer ones. End with your session-result block only once every child you spawned is closed out, because its result feeds your own report.

Close out each turn by its state:
- `done`: use `REPORT`.
- `blocked` with a result block (it ended its turn on one named obstacle, such as a read its guard refuses): ask what unblocks it before any human does. Spawn a helper session that has the access (a `task-investigator` or `task-sweeper` for a read-only measurement, or a coordinator-scope session), put its answer in the blocked child's next turn, and resume the child. Raise a needs-human item only when no session you can spawn has the access.
- `blocked` on a stalled session (no result block): carry its needs-human items up to your own report. On the interactive backend a stalled child stays running; the user answers it with `task_session.py attach <task-worktree> <child>`, the child carries on by itself, and `repair` then collects its result. On the headless backend, the next turn carries the answer. Don't start a new turn for it.
- `failed`: the script has already retried once. Raise a blocking needs-human item naming the session ID and scope from `SESSIONS.md`, so a human can `cd <scope> && claude --resume <id>`.
- `abandoned`: its runner died (a killed parent, a closed terminal). Run the step again as the unit's next round, with its last handoff.

Done when no row in `<own>/SESSIONS.md` is `running`. The only sessions left running belong to `blocked` children still waiting for an answer, and your report lists each one as a needs-human item.

## Follow live

`task_session.py session <task-worktree>` prints the task's session name and the commands to watch it. `task_session.py list <task-worktree>` lists its live children, and `task_session.py attach <task-worktree> [<child>]` shows one live in any terminal (Ctrl-] detaches), on Windows, Linux, and macOS alike; `ATTACH` in each `run` report gives the command. On the headless backend `attach` follows the turn's log. A child that stops on a question or a permission prompt waits until someone answers there; after `TASK_STALL_MINUTES` its turn is reported `blocked`.
