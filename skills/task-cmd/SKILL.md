---
name: task-cmd
description: Use when the user picks a task and an action to run on it, because each action must start in a fresh, cleared session. Clears, then runs the command.
disable-model-invocation: true
---

# task-cmd

A launcher: it picks the command, and a fresh session runs it, so the command starts on a clean context. Input is `[<task>] [<action> [<feedback text>]]`; `<task>` is a slug, a folder name, or a unique fragment of either. `<task-cmd>` is this skill's base directory. Run from the tracking repo. Load `hitl` for the pickers below. Word each picker option by the task's title and where it stands, not its slug or unit IDs, so the user can choose from the chat message alone (`task-rules`, Pointing the user).

## Steps

1. **Find tasks.** Run `py3 <task-cmd>/../task-ask/scripts/list_tasks.py [<task>]`; its header gives the output format. Done when you hold that output. `COUNT: 0` means no task matches: tell the user, and stop.

2. **Pick the task.** A `<task>` that matches exactly one task is picked. Otherwise print the listed tasks as a table (slug, title, phase statuses), then ask through `hitl`: the four most recent unfinished tasks (a phase not yet `approved`, or a `TASK.md` not marked `done`) as options, each linking its `REPORT.html` or `TASK.md` as evidence, and **Answer in words** for a typed name. Done when exactly one task is chosen.

3. **Pick the action.** An `<action>` given in the input is picked. Otherwise ask through `hitl`, one option per action that applies to the task's phase statuses:

   | Action | Applies when | Command |
   |--------|--------------|---------|
   | approve | a phase is `awaiting-approval` (name it in the label) | `/task-orchestrate <task-dir> approve` |
   | continue | the task is not `done` | `/task-orchestrate <task-dir>` |
   | ask | always | `/task-ask <slug>`, plus the question when the user gave one in a note |
   | feedback | a phase is `awaiting-approval` | `/task-orchestrate <task-dir> <feedback text>` |

   `<task-dir>` is the absolute folder from the list output. For feedback with no text yet, ask for it in one line and end your turn; the user's next message is the text, verbatim. Done when you hold one complete command.

4. **Relaunch.** Run the script as your last tool call, with the command in a quoted heredoc so feedback text reaches it verbatim, quotes and all:

   ```bash
   py3 <task-cmd>/scripts/relaunch.py "$(cat <<'CMD'
   <command>
   CMD
   )"
   ```

   It returns at once and fires a few seconds later: it types `/clear`, then the command, into this terminal. End your turn with a single line: the command, and that the terminal must keep focus for the next 5 seconds. Done when the script printed `MODE:`. With `MODE: clipboard`, or when the script failed, the relaunch is the user's: tell them to run `/clear`, then paste the command, which `clipboard` mode has already copied.
