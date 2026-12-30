---
name: task-ask
description: Use when the user asks about a task's state, decisions, or how a result was reached, because the answer must come from the task's own record, not memory.
---

# task-ask

Q&A over the task pipeline's record. Load the `adhd` skill, then the `task-rules` skill for the folder layout and its plain-words rule (Pointing the user). Input is `[<task>] [<question>]`; `<task>` is a slug, a folder name, or a unique fragment of either.

## Steps

1. **Find tasks.** Run `py3 <task-ask>/scripts/list_tasks.py [<task>]` (`<task-ask>` is this skill's base directory) from the tracking repo; its header gives the output format. Done when you hold that output. `COUNT: 0` means no task matches: tell the user, and stop.

2. **Pick.** A `<task>` that matches exactly one task is picked. Otherwise (no name, or a fragment matching several) print the listed tasks as a table (slug, title, phase statuses), then ask through `hitl`: the four most recent unfinished tasks (a phase not yet `approved`, or a `TASK.md` not marked `done`) as options, each linking its `REPORT.html` or `TASK.md` as evidence, and **Answer in words** for a typed name. Done when exactly one task is chosen.

3. **Ask.** With no `<question>`, ask only for the question and end your turn. Done when the user's reply holds the question.

4. **Answer.** Work from the task worktree's files, widening only as the question needs:
   1. `TASK.md`, then the `REPORT.md` of each phase the question touches.
   2. The stage files behind the report's claims: discoveries, `PLAN.md`/`SPEC.md`/`TEST-PLAN.md`, implementation results, test, MR, and review files.
   3. `logs/` and `handoffs/` for how a result was reached (what was searched, which commands ran, what came back). Search them (`grep`) by ID or keyword rather than reading whole transcripts; give a large log to a subagent with the question and the path.
   4. Code the task changed: read it in the shared clone `../<repo>` or the spec's code worktree, with `git -C` at the recorded branch or SHA.

   Done when each claim in the answer cites the file (or file and ID) it came from, and the answer separates what the record states from what you infer. When the record does not answer the question, say so and name where it would have been.

The skill only reads: it edits no task file, commits nothing, and runs no pipeline script that writes.
