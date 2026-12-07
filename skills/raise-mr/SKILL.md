---
name: raise-mr
description: Merge request raiser. Create or update a merge request whose description proves the change with real evidence. Use to raise or refresh the MR for the current branch, or for a task-pipeline implementation unit.
---

# raise-mr

Input, in the pipeline: `<task-dir> <unit> <round> <handoff-path>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session and read its `EVIDENCE.md`. Then read the handoff, `implementation/P<NN>-*.md`, and the latest `implementation/tests/<unit>-T*.md`. Each code worktree that the result file names gets one MR. When the unit spans several repos, raise them in dependency order and cross-link them by `!iid`. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

The MR lets a reviewer opening it cold answer four questions: what problem changes, what changed, what proves it, and what is still unverified. Never fabricate a check, URL, result, or screenshot.

Your authority and the mutation rule are in the Outward actions section of `task-rules`.

## Steps

Every step uses this skill's `scripts/mr.py`, run against a code worktree.

1. **Readiness.** For each code worktree, the latest test file's verdict is `pass`, and `mr.py ready <worktree> <tested-sha>` passes: a clean tree, not the default branch, `git diff --check`, and HEAD at the tested SHA. If either fails, stop with `MR: changes` and the finding `rerun test-change at <SHA>`.

   The ticket key comes from your brief, or else from the repo's convention for work without a ticket. Done when every worktree passes these checks.

2. **Push** with `mr.py push <worktree>`: a normal push (usually a no-op, because every commit is already pushed). Done when it prints `PUSHED`, meaning the remote SHA equals HEAD.

3. **Write the description** per [`DESCRIPTION.md`](DESCRIPTION.md). Upload every before and after evidence file with `mr.py upload <worktree> <files…>`, then embed the returned Markdown with each item's label. Done when `mr.py lint <description-file>` prints `LINT: clean`.

4. **Create or update the MR.** Run `mr.py find <worktree>` first.
   - `NONE`: `mr.py create <worktree> "<title>" <description-file> --target <TARGET> [--squash] [--remove-source]`. `<TARGET>` comes from the result file: the default branch, or the dependency's code branch for a stacked spec. Add the last two flags when the repo convention expects them.
   - An existing MR: its `AUTHOR` must be the current user (`MINE: True` from `mr.py show`) and its head the expected SHA. Then `mr.py put <worktree> <iid> <description-file> [<stale-strings-file>]`.

   Each makes exactly one mutation, then reads back the MR (`mr.py show`) and checks the description byte for byte. Check that the image and video references are present. A timeout, a duplicate, or a readback mismatch is `AMBIGUOUS_MUTATION` (mutation rule). Done when `mr.py show` prints the expected URL, author, branches, and SHA, and the description matches exactly.

5. **Record.** Write `implementation/mr/<unit>-M<round>.md` with: the MR URL and IID, the SHA, the readback, and each finding numbered `M<round>-<n>`. The outcome is `raised` when the MR is created or updated and the readback matches; otherwise it is `changes`.

   Add the MR URLs to `implementation/P<NN>-*.md`. Commit with `py3 <task-rules>/scripts/task_git.py commit "$TASK_WORKTREE"`. Done when the MR file names every MR of the unit and is pushed.

End with the session-result block plus `MR: raised | changes`.

## Standalone

Input: `[<MR URL or !iid>]`, defaulting to the current branch's MR or a new one.

- **Readiness:** the passing test file is the latest `T<n>.md` in the workspace whose SHA is HEAD. Without one, offer to run `test-change` first; if the user declines, the description lists every behaviour under what is unverified. `mr.py ready` takes HEAD as the tested SHA.
- **Target and ticket:** the target is the branch the user names, else the default branch. The ticket key comes from the branch name or the user.
- **Record:** write the MR file as `M<n>.md` in the workspace. There is no result file to update and nothing to commit.
- **Babysit:** when the outcome is `raised`, hand the MR straight to `babysit-mr`: invoke the `loop` skill with `/babysit-mr <MR URL>`. Done when the loop's first iteration has run and its next wake-up is scheduled; name the MR URL and the next wake-up in your final message.
