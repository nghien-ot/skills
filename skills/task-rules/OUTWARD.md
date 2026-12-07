# Outward actions

The single source for what the pipeline may do outside the tracking repo, on the unit's own code branch and MR (authored by the current user, on a branch other than the default):

| Who | May, without asking |
|-----|---------------------|
| every session | normal pushes to task branches (`task_git.py`) |
| `raise-mr` | create or update the unit's MR, upload its evidence |
| `babysit-mr` | the round-start rebase with its exact-lease push (`REBASE.md`); review triggers (`REVIEWERS.md`); replies on evidence-only threads, one evidence-backed pushback per thread at confidence 80 or more (`THREADS.md`), and resolving threads that are addressed; retries of jobs failed for proven infrastructure reasons (`CI.md`) |

Every one of these follows the **mutation rule**: read the current upstream state first; reuse a matching action, or perform exactly one; read back its ID, content, and SHA before continuing. Duplicate, conflicting, timed-out, or unverifiable state is `AMBIGUOUS_MUTATION`: record it as a blocking finding, and never repeat the action.

Everything else waits for the user's explicit request: plain force-push, approving, merging, auto-merge, deploying, deleting a branch, assigning reviewers, posting for human review, and changing CI, runner, or project configuration.
