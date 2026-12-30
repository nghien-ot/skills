# A pipeline child: its context and its launcher

Read before your first `run` (`SKILL.md`, Run a child), and when a child starts on the wrong backend, model, or shell, or resumes when it should start fresh.

## What the child knows

A child is a function call: its input is its profile, its prompt, and the paths its parent handed it. The parent's conversation stays with the parent. The child's name fixes the rest.

- **Profile** (`profiles.json`): `work`, `review`, `test`, `raise-mr`, `babysit`, `coordinator`, `orchestrator`, `monitor`, or `offload`. It names the brief and the narrative the child may not read.
- **Model** (`profiles.json` `model`): every child runs on it; `TASK_CLAUDE_MODEL` overrides it. `task_session.py route <child>` prints the profile, unit, backend, and model a name resolves to.
- **Brief**, injected at SessionStart by `hook_brief.py`: a `unit` brief carries the task statement and the `G` decisions that bind that unit; a `phase` brief carries the phase, its units, and the decisions it gates on.
- **Agent types** (`agents.json`): every child can start the `task-*` types `DELEGATION.md` names, each with its own model and tools.
- **Guard** (`child_guard.py`), on Read, Grep, Glob, and Bash. The child reads its scope, the task worktree minus other tasks' folders, its own unit's paths in the tracking folder, the paths named in its `run` prompts, and the clones and worktrees it made with `task_git.py`; its subagents read only the paths in their own brief. Method and skill files stay open to all by full path under `~/.claude/skills/<skill>/`. One refused path fails the whole command, so name the one path you need: a `find` rooted at `~/.claude`, or a `||` fallback that writes to `/tmp`, sinks the part that was fine.

## Resume or start fresh

- **Scope role** (a plan or implement unit's step child, `plan-P<NN>-<step>` or `implement-P<NN>-<step>`): always resumes. It keeps its context for the whole scope, and compaction trims it.
- **Any other child**: resumes until its context passes `TASK_RESET_TOKENS` (default 120000), then its next plain turn starts fresh and continues from the state on disk (`SESSIONS.md`, `TASK.md`, the phase report). Handoff and retry turns always resume.
- **After a coordinator died** (a crash, a plan limit, a skills change): start its children fresh, because a resumed session keeps the skill text it already read. Kill the old child runners, then pass `fresh` as `run`'s fifth argument on each child's first turn. A child you stopped this way reads `failed` or `abandoned` with no result; that is your own stop, so re-run the step and raise no needs-human item for it.

## What the script does

**Start.** It starts the child on the backend chosen at setup (`setup.py backend`), under the task's one session name (the task worktree's name), in the scope, with `--permission-mode bypassPermissions --add-dir <task worktree>` (`TASK_PERMISSION_MODE` overrides).

- **Interactive backend:** a real `claude` session in a pseudo-terminal the user can attach to and type into. The script accepts the folder-trust prompt and pastes the prompt in once the session is ready.
- **Headless backend:** one `claude -p` turn at a time, with the prompt on stdin, for plans that allow non-interactive use.
- **Shell:** the ambient shell, wrapped with `$TASK_SHELL -c` when `TASK_SHELL` is set, so a repo's toolchain is available without the child inheriting the parent's shell.

**During the turn.** It keeps `<own>/logs/<child>.<turn>.md` current and regenerates `<own>/SESSIONS.md`. A stop while background work still runs, with no `done` or `failed` reported, is a pause. No transcript activity for `TASK_STALL_MINUTES` (default 20), such as a wait on a question or permission prompt, ends the turn `blocked`.

**Retries.** A failed turn is retried once with "continue"; a rate-limited one up to 5 times with a growing wait.

**End.** The `Stop` hook marks the end of the turn and supplies the reply. A `done` or `failed` child's session closes, and its next turn resumes it; on the interactive backend a `blocked` child's session stays open and is reused.

**Limits.** `TASK_MAX_PARALLEL` (default 4) children per `<own>`, and `TASK_MAX_WINDOWS` (default 8) per task.

**Output.** `CHILD`, `TURN`, `STATE`, `EXIT`, `SCOPE`, `PLAN`, `LOG`, `ATTACH`, the child's result lines (`STATUS`, `REPORT`, `NEEDS-HUMAN`, `SKILLS`, `SUMMARY`, `VERDICT`, `MR`, `HANDOFF`), and `ERR` for a failed turn.
