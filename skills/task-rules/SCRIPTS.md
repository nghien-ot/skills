# Pipeline scripts

Read before running a pipeline script you have not used in this session, to find which one does a step (`task-rules`, Scripts).

Each script prints `usage` when run without arguments, and prints `KEY: value` lines to read back. Run each as `py3 <path>`: `py3` is `py -3` on Windows and `python3` elsewhere.

| Script | Does |
|--------|------|
| `<task-rules>/scripts/task_session.py` | run sub-sessions on the configured backend (interactive pseudo-terminal or headless), hand off, wait, tabulate, list and attach; pick the child's profile and model (`route <child>`), inject its brief, and start a fresh session past `TASK_RESET_TOKENS` (the `spawn-session` skill, `CHILD.md`) |
| `<task-rules>/scripts/task_brief.py`, `hook_brief.py` | the brief a session opens with, and the SessionStart hook that injects it |
| `<task-rules>/scripts/profiles.json`, `child_guard.py` | the profiles a spawn picks from, and the PreToolUse guard that keeps a child's and its subagents' reads inside their scope and the paths they were handed |
| `<task-rules>/scripts/agents.json` | the `task-*` subagent types every child gets (`DELEGATION.md`) |
| `<task-rules>/scripts/child_context.py` | the context a session carried on its last call; `task_session.py` compares it to `TASK_RESET_TOKENS` |
| `<task-rules>/scripts/verify_plan.py` | a plan unit's artifact set checked mechanically: citations resolve, IDs are defined, budgets hold, every user story has a scenario, each risk's `Proved by` resolves to a scenario, a monitor, or a rollback step |
| `<task-rules>/scripts/loopdoc.py` | the loop-document word cap measured the one way: a file's words from the top to the first `## Response`, `## Verdict`, or `VERDICT:` line, headings dropped |
| `<task-rules>/scripts/repo_type.py` | a repo's recorded type, and recording one (the `repo-type` skill) |
| `<task-rules>/scripts/task_git.py` | task worktree init and attach, the shared read clone (`clone`), unit base tags, locked path-scoped commits, code worktrees and their `code-close`, the `.tmp/` worktrees (`code-before`, `explore`, `drop`), `cleanup`; pushes every commit to its task branch; `finish` merges the task into the default branch and cleans up |
| `<task-rules>/scripts/stack_check.py` | whether a stacked MR still merges cleanly once its base squash-merges: the regions both its own commits and its base's change (`OVERLAP`), and a merge of the child against the base squashed onto the default branch (`SQUASH_SIM`); `VERDICT: ok` or `split-overlap` |
| `<task-rules>/scripts/evidence.py` | evidence folder, manifest with SHA-256 and dimensions, before/after pair check |
| `<task-rules>/scripts/look.py` | every look at an image: `look.py` prints the prompt for a `task-image-reader` subagent, which answers the question, so the image never enters the main context |
| `<task-rules>/scripts/browser.py` | every browser step: a tab in a dedicated browser profile on 127.0.0.1; page shots, console capture, DevTools, and `eval` |
| `<task-rules>/scripts/serve.py`, `view_server.py` | an HTML file served on 127.0.0.1 from its repo root, printing the full URL; `wait <file>` blocks until the user sends a reply from that page and prints it; `stop` ends the servers |
| `<task-rules>/scripts/report_html.py`, `verify_report.py` | render a view or `REPORT.md` to one self-contained page (`VIEWS.md`), with a ```` ```pair ```` block for design and build images side by side; check it for duplicate ids, broken links, raw Markdown, network loads, unrendered diagrams, missing pair images, and the prose budget |
| `raise-mr/scripts/mr.py` | MR readiness, push, find, upload, description lint, create (`--draft`) and `undraft`, put with exact readback |
| `task-ask/scripts/list_tasks.py` | list the tasks of the tracking repo, from every worktree, without a model |
| `task-monitor/scripts/scan.py`, `land.py` | the new signals in a running task since the last scan, without a model; the monitor's locked, compatible commits to the skills repo |
| `babysit-mr/scripts/rebase.py`, `mrstate.py` | the rebase contract (`start … --merge` merges the target in instead); CI jobs, traces, and retries; the automated reviewer; threads and single comments (`note`); one-shot MR state for `/loop` iterations |
| `<task-rules>/scripts/tasklib.py` | helpers the scripts share; imported, never run |
