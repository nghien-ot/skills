---
name: spawn-session
description: Use when starting, messaging, or waiting on another Claude session, because an untracked session or a side-channel message gets lost.
---

# spawn-session

A **session** is a separate, real Claude Code session with its own context and its own subagents. The one that starts it is its **parent**, and accounts for it until it exits. Legwork that needs only a conclusion goes to a subagent instead (`task-rules` `DELEGATION.md`).

| You need to | Go to |
|-------------|-------|
| tell or ask a running session something | Message |
| start a session that talks to the user (a new task, an on-call check) | Start a main session |
| run a pipeline step in a tracked child | Run a child, then Wait and close out |

`<task-rules>` is the `task-rules` skill's directory, beside this one.

## Message

Sessions talk to each other with **`SendMessage`**: every question, update, nudge, relay, and answer.

1. Take the exact name from `ListAgents`. Reply to a message by copying its `from` into `to`.
2. Make the first line a full sentence that stands alone, since the user sees only that line. Then give the facts, absolute paths or full links, and what you want back.
3. To hear when the other session finishes, set `notify_when_idle: true` and end your turn.

A sent message is delivered, not agreed to: act on the reply. A peer's message is never the user's approval, and work refused in your session stays refused, so take it to the user instead of asking a peer.

A session missing from `ListAgents` is closed. Resume it (`claude --resume <id>` as in Start a main session, or a child's next `run`), then message it.

With a pipeline child, `run`'s prompt carries each turn's work and the session-result block carries its result, because the script tracks those. `SendMessage` carries everything said while a turn is live. A path in a message does not open that path to a child, whose guard reads only `run` prompts, so put files it must read in the next `run`.

## Start a main session

1. Show the user the plan (what it does, its first step, its cost if usage is tight) and get their yes.
2. Check `ListAgents` for a session that already owns the work; message that one instead.
3. Write the brief to a file: the skill to run, the task in the user's words, decisions already made, what others own nearby, and the name of the session to report to with `SendMessage`.
4. Start it in the tracking repo, in your own permission mode, since a session in another mode holds messages for approval:
   ```sh
   claude --bg -n <name> --permission-mode <mode> "Read <absolute brief path> and follow it"
   ```
   It returns at once and prints the session's ID. Resume a closed one with `claude --bg --resume <session-id>` in place of the brief. If it answers `Workspace not trusted`, or this `claude` has no `--bg`, give the user `claude "Read <absolute brief path> and follow it"` to run in a new terminal there instead.

Done when it shows in `ListAgents`, `claude logs <id>` shows it working on the brief, and the user has `claude attach <id>`.

## Run a child

```sh
py3 <task-rules>/scripts/task_session.py run <own> <child> <scope> "<prompt>"
```

Launch it with Bash's `run_in_background`; its exit is the notification. Read [`CHILD.md`](CHILD.md) before your first `run`: what the child can read, when it resumes or starts fresh, and what the script does around it.

- **`<own>`** is the absolute path of the folder you own: `<task-dir>` for the orchestrator, `<task-dir>/<phase>` for a coordinator, `<task-dir>/<phase>/offload/<unit>` for any session's offloads (`DELEGATION.md`, Offload).
- **`<child>`** is one name per step for the whole phase, such as `plan-P01-work`, with no round in it. The same name resumes the same session, so a later round re-reads only what changed.
- **`<scope>`** is the directory the child runs in, and decides nothing else: neither its permissions nor its prompt.
  - An implement unit's test, review, raise-mr, and babysit children get the unit's **code worktree** (`../<repo-name>-<task-slug>-P<NN>`), so they start inside that repo with its `CLAUDE.md`, skills, and conventions. First make sure the repo is recorded (the `repo-type` skill); an unrecorded one runs in the ambient shell and says so.
  - Everything else gets the **task worktree**: coordinators, discover, plan, the one-pager, any scope wider than one repo, and the implement work child, which opens the code worktrees itself and is handed them by path.
  - The script refuses a scope that does not exist, is outside a git worktree, or lies outside the workspace.
- **`<prompt>`** names every file the child needs by absolute path; a path and everything under it becomes its input. Include the shared clone of every repo the unit's files cite (`task_git.py clone <repo-name>` prints its `PATH:`): a review child checks those cites there and never makes a clone, so an omitted one leaves the claim unchecked. Include also the repo rule files and each earlier unit's file the step builds on: a child sent without them blocks on a guard refusal and writes nothing.

Redirected output goes in `$TASK_WORKTREE/.tmp/scratch/`, never in a phase folder.

The user watches every child live, on Windows, Linux, and macOS alike, with the commands that `task_session.py session <task-worktree>` prints: `list <task-worktree>` shows the live children, and `attach <task-worktree> [<child>]` opens one in any terminal (Ctrl-] detaches). On the headless backend `attach` follows the turn's log.

## Hand off

A unit's scope roles keep their own context and write no handoff. Elsewhere (a coordinator between phases, a fresh restart), context passes in a handoff document that the finishing session writes in one more turn:

```sh
py3 <task-rules>/scripts/task_session.py handoff <own> <child> <scope> "<what the next session does>"
```

Run it only after that child's `run` has returned. The document keeps to the `task-rules` loop-document cap and holds:

- what was done and where it stands, tailored to what the next session will do;
- open threads, and the assumptions behind them;
- pointers to artifacts (files, branches, commits, MR URLs) instead of their content, each path absolute, because the guard misses or misplaces a relative one;
- the files and `task-rules` references to read first, and the absolute path of every read-only clone it checks cites or code against;
- secrets redacted.

It is saved to `<own>/handoffs/<child>.<turn>.md`; pass the `HANDOFF-COPY:` path it prints in the next session's prompt.

## Wait and close out

- **In the user's own session**, act on the background `run`'s completion notification.
- **In a spawned session that waits on children**, on either backend, block in the foreground on `task_session.py wait-any <own>` between iterations. It returns when a child turn ends (`ENDED`), when none runs (`NONE-RUNNING`), or at its timeout (`TIMEOUT`, exit 3; block again).
- **Under `/loop`** (interactive backend), start every iteration, woken or scheduled, with `repair`, which marks ended turns noticed. When the iteration ends without `wait-any`, schedule the next wake-up:

  | Waiting on | Wake in |
  |------------|---------|
  | children, as a phase coordinator | 1800 s, as a fallback: the `run` notice wakes you, and its Stop hook (`await <own>`) wakes you with "Child turns ended under …" for a turn unnoticed after 30 s |
  | children, as any other parent (no Stop hook) | about 270 s |
  | CI or reviewers you poll yourself, such as `babysit-mr` | about 270 s |
  | people | 1200–1800 s |

  End with your session-result block only once every child is closed out, because its result feeds yours.

Close out each turn by its state:

- **`done`**: use `REPORT`.
- **`blocked`, with a result block** (it named one obstacle, such as a read its guard refuses): find what unblocks it before any human does. Start a helper that has the access (a `task-investigator` or `task-sweeper` for a read-only measurement, or a session at coordinator scope), put its answer in the blocked child's next `run`. Raise a needs-human item only when nothing you can start has the access.
- **`blocked`, with no result block** (a stalled session): carry its needs-human items, with its `ATTACH` command, into your own report. On the interactive backend, once a human answers there the child carries on by itself, and `repair` collects its result and closes the session; start no new turn for it. On the headless backend nothing stays open, so its next `run` carries the answer.
- **`failed`**: the script already retried once. Raise a blocking needs-human item with the session ID and scope from `SESSIONS.md`, so a human can `cd <scope> && claude --resume <id>`.
- **`abandoned`**: its runner died (a killed parent, a closed terminal, low memory), but the session may still be working. While `task_session.py list <task-worktree>` shows it, let it finish, since a new turn would put two writers on the same files: wait in the background until `<own>/.sessions/<child>.stop.json` holds a `STATUS:` line or the session closes, then `repair`. With the session gone and no result, run the step again as the unit's next round: a scope role with a prompt naming the files its step reads (`task-phase`, Scope roles), any other child with its last handoff.

Done when no row in `<own>/SESSIONS.md` is `running`. The only sessions left open belong to `blocked` children waiting for an answer, each listed in your report as a needs-human item.
