# test-change

Tester for one implementation unit of the task pipeline. [`task-phase`](../task-phase/README.md) runs it in a fresh sub-session after the code review is satisfied.

## What it does

- **Before and after:** every piece of evidence is a pair. The same scenario runs on the base commit (in a separate worktree) to show the problem or the missing feature, and on the fixed SHA to show the fix. A before that already looks fixed counts as a failure.
- Follows the plan's `TEST-PLAN.md` (agreed with you at the plan gate) first: every scenario in it becomes a required pair.
- Records the base and fixed SHAs, classifies the diff by change type, and maps each spec user story to a before/after pair.
- Runs typecheck, unit tests, and medium tests on the fix. Runs the new tests on the base too, where they must fail. Baseline failures are kept separate from failures this unit causes.
- Runs the app or service in the environment of the test method you agreed at task start, and uses it the way a user or client would, on both sides. Each pair is judged by a `task-image-reader` subagent (`look.py` prints the prompt), so screenshots never enter the main context. A capture it cannot obtain goes to you straight away and stays `NOT OBTAINED`; it is never replaced by a synthetic one. What it captures depends on the change type:
  - **UI:** before/after screenshots of every state, and the same Playwright script recorded on both sides for any flow a user drives or that changes over time;
  - **Backend:** the same `curl` requests, with DB readbacks, on both sides;
  - **CLI:** commands with their output;
  - **Migrations:** readbacks before and after.
- Checks that every scenario has both sides (`evidence.py pairs`). Then blind verifier subagents, which see only each pair and its story, view every image and video still. The tester adjudicates their verdicts.
- **Visual audit** (`VISUAL-AUDIT.md`): for a UI unit with a design source, captures design and build pairs for every state, runs one blind auditor per pair, and passes only with zero unregistered differences and zero anomalies at the final SHA.
- Saves media to `../.task-evidence/<task-slug>/<unit>/{before,after}/`, outside every repo. The tracking repo records only a manifest (path, SHA-256, what the file shows) in `implementation/tests/<unit>-T<n>.md`, together with a `pass`/`fail` verdict. A failure sends the unit back through receive-review and review.

The evidence rules are in [`task-rules` EVIDENCE.md](../task-rules/EVIDENCE.md).

## Standalone

Run `/test-change [<MR URL or !iid>] [<spec>]` on any feature branch. It builds the scenarios from the spec's user stories and the diff, agrees a test method with you the first time (kept for the next run), and writes its result to `~/.cache/agent-work/<repo>/<branch>/`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

- Whatever the code repo needs to run locally (a local DB, seed data, `node_modules` with Playwright for UI work).
- Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
