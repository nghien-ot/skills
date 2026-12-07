# repo-type

What a code repo is — its type and a one-line description — recorded once in the tracking repo's `repo-types.json`, so no session works it out twice.

## What it does

- **Looks up** a repo from a path: the repo name comes from the path's git common directory, so a code worktree at `../<repo>-<task>-P<NN>` resolves to `<repo>`. Inside a monorepo, the deepest recorded app path containing the path wins, and the repo-level type answers when nothing matches.
- **Records** a repo that has none: a subagent explores the repo, the session settles one type per app root, and `repo_type.py set` merges the entry, commits it to the tracking repo's default branch, and pushes.

## Requirements

- `git` and `jq`.
- The tracking repo's main checkout on its default branch and clean when `set` runs; `set` refuses otherwise, locks against a concurrent writer, and rolls a failed push back.
- Install it alongside the other task skills; see [`task-orchestrate`](../task-orchestrate/README.md#install).

## Where the file lives

`<tracking-repo-root>/repo-types.json`, committed to the default branch. It is resolved from `$TASK_TRACKING_REPO` when a session exports it — the pipeline's spawned sessions do — and from the current directory's repo otherwise.

## Entry shape

```json
{
  "my-web-app": {"isMonoRepo": false, "type": "frontend", "desc": "Phoenix web app"},
  "my-monorepo": {
    "isMonoRepo": true,
    "type": "backend",
    "desc": "Go monorepo",
    "paths": {"services/api": {"type": "backend", "desc": "the API service"}}
  }
}
```

`type` is a repo type. `paths` is present only for a monorepo. `desc` is one line of context a child session can be given.

## Scripts

The mechanics live in [`task-rules/scripts/repo_type.py`](../task-rules/scripts/repo_type.py), beside the pipeline's other shared scripts:

| Command | Does |
|---------|------|
| `repo_type.py get <path>` | resolve a path to `REPO`/`MONO`/`PATH`/`TYPE`/`DESC`, or `TYPE: unknown` |
| `repo_type.py set <repo>` | merge a repo entry read as JSON on stdin, commit and push it |
| `repo_type.py show` | print the file |

The skill is what a session reaches for to record a repo that is not yet recorded.
