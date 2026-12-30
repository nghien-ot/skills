# spawn-session

How Claude sessions start each other, talk to each other, and wait for each other.

## What it does

- **Message:** sessions talk with Claude Code's built-in `SendMessage`, using names from `ListAgents`. A message from another session never counts as your approval.
- **Start a main session:** shows you the plan and waits for your yes, checks nobody owns the work already, then starts it as a background session (`claude --bg`) from a written brief, which you open with `claude attach <id>`.
- **Run a child:** pipeline steps run as tracked children through `task-rules/scripts/task_session.py`, each in a declared scope (the directory it runs in), with handoffs, wake-up pacing, and a rule for closing out each end state.
- **`CHILD.md`:** what a child can read, when it resumes or starts fresh, and what the launcher does.

## Requirements

- `claude` on `PATH`. `claude --bg` starts only in a folder you have already trusted: run `claude` there once and accept the prompt. Without it, the agent gives you a command for a new terminal instead.
- A session backend for pipeline children, chosen once with `task-rules/scripts/setup.py backend interactive|headless`.
- `task-rules` for the scripts; install it alongside the other task skills, see [`task-orchestrate`](../task-orchestrate/README.md#install).
