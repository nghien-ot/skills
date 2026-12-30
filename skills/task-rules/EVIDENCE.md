# Testing evidence

Read when writing a `TEST-PLAN.md`, or capturing, publishing, or reviewing test evidence.

This is the proof that an implementation unit works. `test-change` captures it, and `raise-mr` publishes it in the merge request. Evidence shows the behaviour itself, running, captured inside the test method the user agreed before work started ([`TEST-METHOD.md`](TEST-METHOD.md)), and it is real evidence as that file defines it. A count of passed tests ("N/N passed") or a path to local notes is a claim, not evidence.

## Test plan first

When the plan has a `TEST-PLAN.md`, it is the user's agreed test plan. `task-plan` writes the proposal; the plan-gate grill confirms or changes it (`G` decisions in `TASK.md`), and a plan feedback round writes any change in. For each scenario it gives: the acceptance condition it proves, the before state and how to reproduce it on the base commit, the steps, the evidence form, the environment and data, and the test level; each entry cites the `G` decision behind it. When the scope ships several MRs, each scenario also names the MR (`P<NN>`, `P<NN>b`) whose change it proves, and is captured in that MR's worktree against that MR's own base, so each MR is proved on its own. Every scenario in it is a required pair, captured in the evidence form, environment, and data it names. The rules below fill in whatever the test plan leaves open; they never remove a scenario from it.

## Before and after

Every evidence item is a **pair**: the same scenario captured twice, with the same inputs, data, viewport, and steps.

- **Before** runs on the code branch's base commit, before the fix. It shows the problem: the bug reproduced, the error returned, the wrong render. For new behaviour, it shows the absence: the endpoint returns 404, the button isn't there, the command is unknown.
- **After** runs on the fixed SHA and shows the same scenario behaving as the spec says.

The before run happens in a separate worktree checked out at the base commit (`<task worktree>/.tmp/worktrees/<code worktree name>-before`, made by `task_git.py code-before`). It uses the same seed data and the same script as the after run, so the before and after differ only in the code. A design source, when one exists, is a third image labelled `reference`. It never replaces the before.

A scenario that cannot run on the base at all (it needs a migration the fix adds, or its code path doesn't exist yet) still gets a before item. That item records the attempt and what happened, such as the error or the missing route, as the before state. "No before" is never an option.

**Prototype.** When the task has a design source (a prototype link, a design-tool file, or a mockup), every rendered before/after set also carries the design as its Prototype image (role `reference`): the design in the same state as the pair, at the same viewport and scale factor as the build, captured in the same browser as the build (`browser.py`, `TEST-METHOD.md`). A state the design has no counterpart for gets the text `no equivalent` in its place. Wherever the set is shown (the test record, the MR description), it is one table per screen state with the columns `| Scene | Prototype | Before | After |`, followed by a `Known gaps` bullet naming each place the build deliberately departs from the design, and why.

## Storage

- Evidence files live in `<parent of the task worktree>/.task-evidence/<task-slug>/<unit>/{before,after}/` — the repos' parent, which a session writes as `$TASK_WORKTREE/../.task-evidence/…` (`$TASK_WORKTREE` is the worktree root that holds the task folder, not the task folder itself): next to the repos, inside none of them. They never enter any repo; the MR description is their only published home, through your merge-request platform's uploads.
- A session refers to media by path and asks about it with `py3 <task-rules>/scripts/look.py <image>... -q "<question>"`. The image is read by a vision subagent, and `image_guard.py` turns a direct image read into that pointer, so it stays out of the main context, where it would ride along on every later call. `look.py` prints the prompt to hand to a `task-image-reader` subagent; the subagent's reply, with what it could not read, is the answer. Ask the decision you need (which state is shown, the exact visible text, whether DevTools and the changed value are in frame), not a description. A `NEXT:` line means the image itself cannot settle it: recapture it larger or cropped, and ask again.
- The tracking repo records only the manifest. For each pair it lists the scenario, the spec user story, the base SHA and the fixed SHA, and for each file its path, SHA-256, dimensions or duration, and what it shows.
- After evidence belongs to one source SHA. After any commit that changes behaviour, rerun the affected after items and replace the old ones. Before items stay valid as long as the base commit stays the same.
- Never capture or publish credentials, tokens, cookies, OTP codes, authorization headers, or signed-URL parameters. Show everything else at full frame, without cropping or masking.

## By change type

Classify each code branch from its diff. A mixed change takes the rules of every type it touches. Each item below is captured as a before/after pair.

**Backend behaviour** (service, API, job, data path):
- Unit tests for each new or changed behaviour. Before: the new tests run against the base and fail (red). After: they pass. Record the command and the result for each.
- Medium tests (the repo's UAT or integration suite). Add or update scenarios for the behaviour, then run them before (failing) and after (passing). Record the command, the result, and the scenario names.
- API run: the service runs in the agreed test method's environment, with its agreed data. For each scenario, record the `curl` command, the trimmed response, and a DB readback that proves the persisted effect. Do this on the base and on the fixed SHA. Cover the happy path and every new error code or status. When a path can't be reached without fault injection, say so and name the test that covers it.

**Frontend or anything rendered** (page, route, component, story, style, theme token):
- Unit or component tests for the new logic, red on the base and green after.
- Screenshots: a before image and an after image of the same state, route, viewport, and component boundary, for every state the change touches, including error and empty states. Capture them from the agreed environment through `browser.py` (`TEST-METHOD.md`), with `shot --full` for the page and `console` output when the change shows in the console. A component harness is used only for a scenario where the user agreed to it. Screenshots are the evidence; DOM dumps, CSS, and accessibility trees don't replace them.
- Video for behaviour that changes over time (loading, progress, async or partial results, retries) or that a user drives (forms, flows, navigation). Write one standalone headless Playwright script using the repo's `node_modules`, and run it unchanged against the before and after apps. Aim for 10–25 s. Save a mid-run still and view it, to rule out a blank or error frame. Keep the `.webm`; your merge-request platform plays it inline.
- Label each image and video with viewport, route or URL, state, capture date, role (`before`, `after`, `reference`), and SHA.

**CLI or tooling**: each command run with its full output, on the base and on the fixed SHA, for the happy path and each new error. Add a terminal recording when the behaviour is interactive.

**Data or migration**: a readback of the data before the migration, a readback after it, plus the rollback run with its own readback.

**No behaviour change** (docs, generated code, config with no runtime effect): `Testing evidence: N/A`, with the reason.

## Done

Evidence is complete when all of these hold:
- every `TEST-PLAN.md` scenario and every spec user story maps to at least one before/after pair;
- every required type above has its pairs;
- each before shows the problem or the absence, and each after shows the spec's behaviour;
- every image and video still has a look.py answer, held alongside its path;
- with a design source, every rendered set has its Prototype image or `no equivalent`, and the departures are listed under `Known gaps`;

A before that already shows the fixed behaviour means the scenario doesn't exercise the change. Count it as a failure, not as evidence.
