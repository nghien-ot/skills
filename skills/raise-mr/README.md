# raise-mr

Raises the merge request for one implementation unit of the task pipeline. [`task-phase`](../task-phase/README.md) runs it as the unit's long-lived MR role after tests pass. In the pipeline it opens each MR as a **draft**; the unit's reviewer then reviews each MR's diff there, and [`babysit-mr`](../babysit-mr/README.md) marks it ready once clean.

## What it does

- Checks readiness: clean tree, `git diff --check`, and HEAD equal to the SHA that the passing test file covers.
- Pushes the code branch normally (never with force) and reads back the remote SHA.
- Writes the description from the repo's MR template, or from a default structure. The description works for a reviewer outside the pipeline: no plan IDs and no local paths, which a leak grep checks. Each update rewrites the whole description to the current state, without changelog notes.
- Uploads each before and after screenshot and video through `mr.py upload`, secret-scanned first: GitLab project uploads, or on GitHub and other hosts the repo's `task-evidence` branch, linked by commit SHA, and shows each scenario as a before/after pair in the description (side by side for images), plus the design/build pairs of a visual audit. Evidence lives only in the MR.
- Creates or updates the MR, then reads back the URL, author, branches, SHA, and the exact description.
- Never approves, merges, or posts for human review; those actions are yours, at the final report. Rebasing, CI, and review rounds belong to `babysit-mr`.

## Script

`scripts/mr.py` covers `ready`, `push`, `find`, `upload`, `lint` (leak and history greps), `create`, `put` (exact description readback, with a stale-text check), and `show` (alignment and conflicts).

## Standalone

Run `/raise-mr [<MR URL or !iid>]` on any feature branch. It uses the latest passing `test-change` result for that branch when there is one; otherwise it offers to run `test-change` first, or it lists the behaviour as unverified in the description. Its MR record goes to `~/.cache/agent-work/<repo>/<branch>/`. Once the MR is raised, it starts `/loop /babysit-mr <MR URL>`, so the MR is babysat until it is clean without you asking. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

- Your platform's CLI logged in: `gh auth login` (GitHub) or `glab auth login` (GitLab). Other hosts run in manual mode (`MANUAL:` lines).
- Your merge-request platform's MCP server.
- Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
