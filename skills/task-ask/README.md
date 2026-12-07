# task-ask

Ask a question about a task and get an answer drawn from the task's own record.

## What it does

- With a task name (slug, folder name, or fragment) it goes straight to that task. With no name, or an ambiguous one, it lists every task and asks you to pick one through `hitl` in your chat channel.
- Listing is a script (`scripts/list_tasks.py`, most recently updated first), so it needs no model; run it yourself with `! skills/task-ask/scripts/list_tasks.py [fragment]`.
- After you pick, it asks only for your question.
- It answers from `TASK.md`, the phase reports, the stage files (discoveries, plans, specs, results, reviews, test and MR files), and the session logs and handoffs, citing the file behind each claim.
- It is read-only: it changes no task file and makes no commit.

## Usage

```
/task-ask                          # list tasks, pick one, then ask
/task-ask <task>                   # pick that task, then ask
/task-ask <task> <question>        # answer directly
```

## Requirements

- The `hitl` skill (the human-in-the-loop channel), set up for the task picker.
- Install it alongside [`task-rules`](../task-rules/README.md), whose folder layout it reads.
- Run it in the tracking repo (any checkout or task worktree).
