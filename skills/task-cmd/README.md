# task-cmd

Pick a task, pick an action, and the command runs in a fresh Claude Code session: the current one is cleared first.

## What it does

- Lists the tracking repo's tasks (`py3 task-ask/scripts/list_tasks.py`) and asks you to pick one of the four most recent unfinished ones through `hitl` in your chat channel; a name or fragment skips it.
- Offers the actions that fit the task's phase statuses:

  | Action | Command run in the fresh session |
  |--------|----------------------------------|
  | approve | `/task-orchestrate <task-dir> approve` (a phase is `awaiting-approval`) |
  | continue | `/task-orchestrate <task-dir>` |
  | ask | `/task-ask <slug>` |
  | feedback | `/task-orchestrate <task-dir> <your text>` (asks for the text) |

- Hands the command to `scripts/relaunch.py`, which waits about 3 seconds for the turn to end, then sends `/clear` and the command:
  - `pty`: inside a pipeline session hosted by `ptyhost.py` (`TASK_PTY_STATE` is set), it writes to that pseudo-terminal;
  - `tmux`: inside tmux, with `tmux send-keys` to the session's own pane;
  - `keystroke`: in any other terminal, it pastes into the focused window (`SendInput` on Windows, System Events on macOS, `xdotool` on X11 Linux). If focus moved, nothing is typed and the command stays on the clipboard;
  - `clipboard`: anywhere else, it only copies the command; you run `/clear` and paste.

  `TASK_CMD_MODE` forces a mode. The command is passed on stdin, so shells that rewrite leading `/` (Git Bash) leave it alone:

  ```sh
  py3 <task-cmd>/scripts/relaunch.py - <<'CMD'
  /task-orchestrate <task-dir>
  CMD
  ```

## Usage

```
/task-cmd                          # pick a task, then an action
/task-cmd <task>                   # pick an action for that task
/task-cmd <task> <action> [text]   # relaunch straight away
```

Keep the terminal focused for about 5 seconds after the picker closes.

## Requirements

- The `hitl` skill (the human-in-the-loop channel), set up for the task and action pickers.
- Install it alongside [`task-ask`](../task-ask/README.md) (its task list) and the pipeline skills it launches.
- Run it in the tracking repo.
- For `keystroke` mode: on macOS, Accessibility permission for your terminal app; on Linux, `xdotool` under X11 (Wayland falls back to `clipboard`); on Windows, nothing extra.
- `scripts/relaunch.py -h` documents `TASK_CMD_DELAY` (seconds before `/clear`) and `TASK_CMD_DRY=1` (print the plan, send nothing), and `TASK_CMD_MODE`.
