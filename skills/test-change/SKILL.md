---
name: test-change
description: Use when a change needs proof it works before an MR, because passing suites alone do not show the behavior. Runs suites, captures before-and-after evidence.
---

# test-change

Input, in the pipeline: `<task-dir> <unit> <round>`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session and read its `EVIDENCE.md`. Then read `plans/P<NN>-*/SPEC.md`, `plans/P<NN>-*/TEST-PLAN.md`, and `implementation/P<NN>-*.md`. You run in your unit's scope — the code worktree, for an `implement` unit — and the code is in the code worktrees that the result file names. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

You are the skeptic: the unit passes only on evidence that was captured and then checked by an independent verifier. From round 2 on you are the same session, so re-run what the diff since your last test file touches and keep the rest. A failure is a fact and goes to the worker; a suggestion goes under `## Notes` (step 5) for the reviewer to rule on.

## Steps

1. **Pin and classify.** For each code worktree, record the HEAD SHA and the base commit (from the result file), and classify the diff by the change types in `EVIDENCE.md`. List every `TEST-PLAN.md` scenario, then every spec user story it doesn't already cover, each with the before/after pair that will prove it. Create the before worktree with `py3 <task-rules>/scripts/task_git.py code-before <code-worktree> <base-sha>`, and the evidence folder with `py3 <task-rules>/scripts/evidence.py dir <task-slug> <unit>`. Name each scenario's files `<scenario>.<ext>` on both sides; when the unit has several MR worktrees, `<MR-id>.<scenario>.<ext>`, with the before worktree made from that MR's base and the after from that MR's HEAD. With a design source, each rendered pair also plans its Prototype image, per `EVIDENCE.md` (Before and after). Done when every story has a planned pair.

2. **Run the suites** on the fixed SHA: typecheck, unit tests, and medium tests, plus every check the repo's `AGENTS.md` or `CLAUDE.md` requires after a change (an acceptance suite, a smoke script), on each MR worktree of the stack, each with its command and result. Then run the unit's new and changed tests against the base, where they must fail. Keep baseline failures (failing on both) separate from failures this unit causes. Done when every suite has results on both sides.

3. **Capture each pair**, as `EVIDENCE.md` prescribes for its type. Run the same script and seed data first in the before worktree, then in the code worktree. Start the service or app in the environment the `Test method` decision names, and drive it the way a user or client would, per `TEST-METHOD.md`. A capture that fails goes to the user as its Blocked section says, and stays `NOT OBTAINED` until it is real. For telemetry behaviour, the evidence is the same `observability` query, run against the before build and the after build. Save files in the folder `evidence.py dir` printed. Hand each pair to an evidence-capture subagent, per `DELEGATION.md`. Brief it with the story, the type rules, both worktrees, and the target paths. For a unit that changes a rendered surface with a design source, run [`VISUAL-AUDIT.md`](VISUAL-AUDIT.md) after the pairs are captured. Done when every planned pair has both files, and the visual audit (when it applies) has finished.

4. **Inspect.** Run `evidence.py pairs <evidence-dir>`; every scenario needs both sides. Then check each pair with `py3 <task-rules>/scripts/look.py <before> <after> -q "<the story; pass when before shows the problem or the absence and after shows the spec's behaviour>"`, per `EVIDENCE.md` (Storage): through a `task-image-reader` subagent, blind to the implementation rationale, the pair and its story only, video as its mid-run still. Run the pairs in parallel and adjudicate the answers; ask again only to resolve a contradiction. Each before must show the problem or the absence, and each after must show the spec's behaviour. A blank frame, an error frame, or an after in the wrong state is a failure, not evidence; `EVIDENCE.md` covers the before. Done when every pair has been viewed.

5. **Write `implementation/tests/<unit>-T<round>.md`** and commit it with `task_git.py commit "$TASK_WORKTREE"`. Within the `task-rules` loop-document cap (250 words; `py3 <task-rules>/scripts/loopdoc.py <file>` before you commit) it holds:
   - the base and fixed SHAs per MR worktree, with the suite results on each;
   - the evidence manifest, from `evidence.py manifest <evidence-dir>`;
   - failures as findings `T<round>-<n>`, each with the story, what happened, and the expected behaviour;
   - `## Notes`: suggestions that are not failures (a weak test, an untested edge), for the reviewer;
   - a verdict: `pass` when every suite is green apart from recorded baseline failures, evidence complete per `EVIDENCE.md` and `VISUAL-AUDIT.md`; otherwise `fail`.

   Done when the file is committed and pushed.

6. **Release what the run started.** Take down the containers started in each worktree with the repo's own teardown, then drop the before worktree with `task_git.py drop <before>`, and close your tabs with `browser.py close`; the evidence folder keeps what they proved. Done when `drop` prints `REMOVED`, and `docker ps` shows no container the run started.

End with the session-result block plus `VERDICT: pass | fail`.

## Standalone

Input: `[<MR URL or !iid>] [<spec>]`.

- **Scenarios:** with no `TEST-PLAN.md`, step 1 builds the list from the spec's user stories and the diff's change types alone.
- **Base:** the merge base from `STANDALONE.md` is the before side; `task_git.py code-before <checkout> <base-sha>` makes its worktree.
- **Test method:** the one in the workspace's `TEST-METHOD.md`, agreed with the user first when it is missing.
- **Record:** write `T<n>.md` in the workspace; nothing is committed.
