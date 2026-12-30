# Standalone mode

`raise-mr`, `babysit-mr`, `review-change`, `test-change`, and `one-pager-security` serve the task pipeline and also run on their own; `receive-review` runs only on its own. A skill runs **standalone** when its input names no task folder (a folder holding `TASK.md`). It then does the same steps on the user's current change. Its `SKILL.md` stays the source of truth for the work; this file says what stands in for the task folder, and each skill's `## Standalone` section adds what is particular to it.

## The change

- **Code:** the branch checked out in the current directory, or the source branch of the MR the user names (URL or `!iid`), checked out with `py3 <task-rules>/scripts/task_git.py explore <repo-dir> <branch> <branch>` so the user's checkout stays as it is. That worktree, and any other temp worktree, lives in the repo's gitignored `.tmp/worktrees/`; drop each with `task_git.py drop <path>` before your last reply. The default branch is never the change.
- **Base:** the MR's target branch, or else the default branch; the fixed point is their merge base.
- **Spec:** what the user said this session, then the MR description, then the ticket its branch or title names. Where a skill needs a spec and none of these gives one, ask the user through `hitl` for the intended behaviour in a sentence or two.
- **Decisions:** none recorded. A choice that a `G` decision would settle in the pipeline goes to the user.

Done when the code, base, and spec are pinned and named in your first message.

## Workspace

Files the pipeline writes into the task folder go to `~/.cache/agent-work/<repo>/<branch>/` instead (`/` in the branch becomes `-`), under the same names without the unit prefix: `R<n>.md`, `T<n>.md`, `M<n>.md`, `B<n>.md`, `H<n>.md`. `<n>` is the next free number there, so a later run continues the rounds. Scratch (redirected output, dumps) goes to the repo's `.tmp/scratch/`, which `task_git.py code-before` and `explore` create and gitignore; empty it before your last reply. Evidence media goes where `py3 <task-rules>/scripts/evidence.py dir <repo> <branch>` points, outside every repo.

The workspace is never committed. Code changes are committed on the change's branch with plain `git`, following the repo's own rules, and pushed with `git push`.

## What carries over

- Read the sibling files of `task-rules` a step names (`EVIDENCE.md`, `OUTWARD.md`, `TDD.md`, `DIAGNOSE.md`, `TEST-METHOD.md`, `DELEGATION.md`) when you reach that step. The rest of `task-rules` (briefs, `SESSIONS.md`, handoffs, branches, gates) is pipeline machinery and stays unloaded.
- **Outward actions** follow `OUTWARD.md` as written: the user asking for the skill authorises what that file lets the skill do without asking, and nothing beyond it.
- **Test method:** with no `Test method` decision, agree one with the user per `TEST-METHOD.md` before capturing evidence, and keep it as `TEST-METHOD.md` in the workspace so the next run reuses it.
- **Browser:** read `TEST-METHOD.md` before the first browser action of any step, a probe, smoke check, or evidence capture alike, and drive the browser through `browser.py` as it says.
- **Sub-sessions** a step would spawn become subagents (Agent tool).
- **Images** still go through `look.py` when the image guard is installed.

## Ending

End with the same result block, printed to the user, plus `WORKSPACE: <path>`. There is no handoff, `SESSIONS.md` row, or `task_git.py` commit.
