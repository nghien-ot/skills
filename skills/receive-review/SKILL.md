---
name: receive-review
description: Use when review findings, test failures, or MR comments on your own branch need acting on, because each point needs a ruling and every accepted one a fix.
---

# receive-review

Input: `<findings>`: a workspace file (`R`, `T`, `M`, `B`, or `H`), an MR (its unresolved threads, read with `py3 babysit-mr/scripts/mrstate.py threads`), or points the user gives, which count as user feedback. This skill runs only standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) first; it pins the change, its spec, and the workspace the steps below use. In the task pipeline a unit's reviewer rules on every point and its worker fixes the accepted ones per `task-rules/FIX.md`; read that file instead when your input names a task folder.

## Steps

1. **Evaluate each point** against the spec `STANDALONE.md` pins:
   - Reviewer finding, test failure, or bot finding: `accept`, or `reject` with a concrete reason (the finding is wrong, out of scope, or conflicts with a decision the user stated).
   - User feedback point: always `accept`. A point you cannot satisfy goes to the user through `hitl`, saying why.

   Done when every point has a ruling.

2. **Fix every accepted point, and sweep its class.** A finding names the instances its author happened to find, and the rule it breaks holds everywhere, so a fix that touches only the named line leaves its siblings standing for the next round. For each accepted point, name the rule it breaks, grep that rule's wording across the change and every decision the user stated this session, and fix each hit. In code, follow `<task-rules>/TDD.md` at the agreed seams (and `DIAGNOSE.md` phases 3–6 for a bug), then run the tests the change touches. For a test finding, make the exact case it names go red on the unfixed code (the bare assertion, the vacuous pass, the skipped line), and read what a plain run prints. Done when every accepted point is addressed, no other instance of its rule is left in the change, and every `path:line@sha` cite you added or touched was opened and shows its claim.

3. **Record and commit.** Append a `## Response` section to the workspace findings file, one line per point: ID, ruling, and what changed or why not; for MR threads or the user's points, write it to `F<n>.md` in the workspace. Commit the fixes on the change's branch with `git`, following the repo's own rules, and push. Done when the response is written and every fix is pushed.

4. **MR threads.** Replying and resolving are `babysit-mr`'s to do (`OUTWARD.md`). List the reply each thread should get in your summary. Done when every thread has its listed reply.

End with the result block `STANDALONE.md` (Ending) describes.
