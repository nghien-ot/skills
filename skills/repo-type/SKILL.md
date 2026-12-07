---
name: repo-type
description: Repo type for a code repo: look up the type recorded for a repo, or record a repo that has none yet. Use before spawning a session into a repo directory.
---

# repo-type

What a code repo is, and the type it is recorded under. One file, `repo-types.json` at the tracking repo's root, records every repo, so a repo is classified once and never re-derived.

`<task-rules>` below is the `task-rules` skill's base directory, shown when that skill loads.

## Look up

```sh
py3 <task-rules>/scripts/repo_type.py get <path>
```

Prints `REPO`, `MONO`, `PATH`, `TYPE`, `DESC`. `TYPE` is the repo type; `PATH` is the monorepo app path the answer came from, or `-`. `TYPE: unknown` means the repo has never been recorded.

Done when you have a `TYPE`, or the word `unknown`.

## Record a repo that has none

Explore it — its `AGENTS.md`/`README.md`, its build files (`go.mod`, `package.json`, a flake), and for a monorepo its app directories — and settle one type per app root. Hand that to a subagent: reading a repo is legwork, and the pipeline's delegation budget spends it there anyway. `backend`, `frontend`, `mobile` and `ds` are the repo types.

`<repo>` is the name `get` prints on its `REPO` line.

```sh
printf '%s' '{"isMonoRepo": false, "type": "frontend", "desc": "Phoenix web app"}' \
  | py3 <task-rules>/scripts/repo_type.py set <repo>
```

`set` merges the entry, commits it to the tracking repo's default branch and pushes. It refuses a dirty or off-default main checkout and rolls a failed push back. Record every app root you found in a monorepo, not only the one in front of you:

```sh
printf '%s' '{"isMonoRepo": true, "type": "backend", "desc": "Go monorepo",
  "paths": {"services/api": {"type": "backend", "desc": "the API service"},
            "web": {"type": "frontend", "desc": "the console"}}}' \
  | py3 <task-rules>/scripts/repo_type.py set <repo>
```

Done when `get <path>` prints the type you recorded.

## When exploration cannot decide

A wrong type runs a session on the wrong toolchain, and that session's own tests will not catch it, so explore before you guess. If the repo genuinely resists classification, leave it unrecorded and raise a `blocking` needs-human item naming the repo and what you could not decide.
