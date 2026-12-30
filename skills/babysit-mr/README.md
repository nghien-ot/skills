# babysit-mr

Babysits one implementation unit's merge request in the task pipeline. [`task-phase`](../task-phase/README.md) runs it as the unit's long-lived babysit role, after the reviewer is satisfied with the draft MRs [`raise-mr`](../raise-mr/README.md) opened. On a clean round it marks each draft MR ready (`mr.py undraft`).

## What it does

- **Exact-SHA ledger:** every review request and result, CI conclusion, reply, and retry is recorded in `implementation/mr/<unit>-B<n>.md` against one source SHA. When the SHA changes, earlier conclusions become history.
- **Round-start rebase** (`REBASE.md`): rebases onto the target every round, pushing with an exact `--force-with-lease`, never plain `--force`. Test evidence carries over only when `git range-diff` shows the unit's commits unchanged; otherwise the unit goes back to testing.
- **Automated reviewers** (`REVIEWERS.md`): posts the trigger in `BOT_TRIGGER` each round and accepts only a fresh, resolved "Review completed / No issues found" note. The chat reviewer is listed but off until you set your own channel and mentions. Before calling a reviewer unavailable, it works out whether the outage is global or specific to this MR.
- **Comment evaluation (`THREADS.md`):** every comment, from the automated reviewer or a person, is checked against the code on the current SHA and gets a verdict (valid, partly valid, invalid) with a confidence score. In the pipeline the babysitter collects each comment as a claim and the unit's reviewer gives the verdict; valid points go to the work session, then test, review, and MR, and the babysitter replies with the ruling. An invalid one gets a single pushback reply with evidence and is resolved; if the commenter pushes back again, it comes to you. Anything that touches a recorded decision (`TASK.md`, `PLAN.md`, `SPEC.md`), or that it is under 80% sure of, comes to you with its evidence, the options, and a recommendation, and gets no reply until you decide. Questions, stale threads, and duplicates get evidence replies and are resolved.
- **CI** (`CI.md`): selects the jobs that gate the MR from the real `allow_failure` value, reads failed traces, and turns application failures into findings. Jobs that failed for proven infrastructure reasons are retried automatically, as long as the failure class stays the same.
- **Runs under `/loop`:** each iteration re-checks reviewers, CI, and new notes, then sleeps until the next wake-up, paced as `spawn-session` (Wait and close out) sets. It stops itself once the MR settles.
- **Watching:** each loop iteration takes one `mrstate.py mr-state` snapshot (approvals, merge or close, new notes, conflicts, moved head). The loop's wake-ups are the polling.
- **Human review mode:** after you post the MRs, a `human` watch loop evaluates new reviewer comments the same way, replying or pushing back only where it is confident. It stops on findings (back to the implement loop), approval, or merge/close.

## Scripts

- `scripts/rebase.py`: `start` (fetch, verify, rebase, then NO_CHANGE, REBASED, or CONFLICT), `publish` (exact-lease push with readback), and `compare` (range-diff verdict, and whether the target moved in files the unit touches). Exit codes map to the named blockers.
- `scripts/mrstate.py`: `mr-state` (one snapshot per loop iteration: state, head, approvals, conflicts, new notes), `ci-jobs` (the real `allow_failure` and class per job), `ci-trace`, `ci-retry`, `bot` (checks the completion-note checklist), `bot-trigger`, `threads`, `reply`, `resolve`, and `note` (one note in full, since the listings cut the body off).

## Left to you

Approving, merging, and posting for human review.

## Standalone

Run `/babysit-mr [<MR URL or !iid>] [human]` on an existing MR; without `/loop` in front, it starts its own self-paced loop. A standalone `raise-mr` starts it for you. The ledger goes to `~/.cache/agent-work/<repo>/<branch>/`. Findings that need code end a round as `changes`; hand them to `receive-review`. Needs-human threads are asked through `hitl`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

- The `hitl` skill (the human-in-the-loop channel), set up, for needs-human threads in standalone mode.
- The [`verifiable-evidence`](../verifiable-evidence/README.md) skill, for the proof behind every thread verdict and reply.
- Your platform's CLI logged in, for `mrstate.py`: `gh auth login` (GitHub) or `glab auth login` (GitLab). Other hosts run in manual mode: each step a script cannot do prints a `MANUAL:` line for you. `task-rules/scripts/provider.py detect` shows which applies.
- Your merge-request platform's MCP server. A chat MCP server is needed only if you enable the chat reviewer.
- Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
