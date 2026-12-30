# task-monitor

A separate agent that watches a running task and improves the pipeline skills while the task runs, without interrupting it.

## What it does

- `task-orchestrate` asks you once per task whether to use it and records your answer as the `Monitor` decision in `TASK.md`, so a resumed run follows it (ask at any gate to switch it). When it is `on`, it starts a `monitor-<phase>-<n>` child next to every phase coordinator, as one more sub-session of the task. It stops by itself once the phase and its coordinator stop running, so each phase starts with a fresh context.
- Every 15 minutes it runs `scripts/scan.py`, which reads the task's `SESSIONS.md`, session logs, `logs/main.md`, and `TASK.md` with no model. The scan prints only the signals that appeared since the last scan:
  - units at round 5 or later (there is no round cap);
  - blocked, failed, or abandoned turns;
  - guard denials;
  - result blocks with a bad status or no `SKILLS` line;
  - turns with many failed commands or very many tool calls;
  - one command shape repeated across units (a candidate for a script);
  - anything new that you wrote at a gate.

  The first scan of a task that is already under way prints counts per signal kind instead of every signal.
- For each signal it reads only the lines around it, then gives it one cause: a skill gap, a mechanical step a script should do, a one-off slip, or something outside the skills. It edits the skill at the cause's single source of truth once a pattern repeats, or on first sight when the gap is plain. It keeps patterns across tasks in `~/.cache/task-monitor/LEDGER.md`.
- Edits land straight on `main` of this repo through `scripts/land.py`, under a lock shared by parallel monitors. `land.py` skips any file you have uncommitted changes in. Scripts are replaced atomically and stay compatible, so a running session never reads a half-written file and never gets an unexpected interface. When the agent's skills folder links here (a symlinked install), an edit goes live for the next session that loads the file. Sessions already running keep what they read.
- It never writes to the task: no task files, no commits there, no typing into a session's window.
- Its result's `SUMMARY` (edits landed, patterns held) appears in the orchestrator's gate message.

## Token use

A quiet tick costs one script call. It loads no other skill up front and loads `skill-management` and `writing-for-agents` only before its first edit. It reads at most 60 lines per signal. When more than three signals need reading, it sends them to one subagent.

## Usage

Started by `task-orchestrate`. To watch a task by hand, start it in that task's worktree:

```
/loop /task-monitor <task-dir>
```

## Requirements

- Install it with [`task-rules`](../task-rules/README.md) and [`task-orchestrate`](../task-orchestrate/README.md), as symlinks into this repo (see the root README), so its edits go live.
- The skills checkout stays on `main`, with push access to `origin`.
- `skill-management` (this repo) and `writing-for-agents` (the `mattpocock-skills` plugin), which it loads before editing.

Settings: `TASK_MONITOR_HOME` (state and ledger, default `~/.cache/task-monitor`), `TASK_MONITOR_MAX_SIGNALS` (12 per scan), `TASK_MONITOR_HEAVY_CALLS` (120), `TASK_MONITOR_ERRORS` (5), `TASK_MONITOR_REPEAT` (4 units).
