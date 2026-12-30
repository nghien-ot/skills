# Test method

Before any work starts, the agent proposes how the change will be tested, proves that method can capture **real evidence** today, and gets the user's agreement. Everything later (the plan's `TEST-PLAN.md`, `test-change`, the MR's evidence) works inside the agreed method.

**Real evidence** is captured from the running system, driven the way a user or client drives it: a real browser session with a real login, its network tab and console at full frame, a real API response, real CLI or CI output, a real review-bot run. **Synthetic** evidence stands in for that capture: generated or mocked images, fabricated tokens or sessions, hand-written payloads, a component harness, a log line typed instead of emitted. A synthetic form is allowed only for a scenario where the user agreed to it at this gate, by name.

Every browser step goes through `py3 <task-rules>/scripts/browser.py`: `start` runs a local Chrome, Chromium, Edge, or Brave with a dedicated profile and a debugging port on 127.0.0.1, never the user's everyday profile. `open <url>` opens the tab, `shot [--full]` captures the page, `console` collects console messages and errors, `devtools` opens DevTools for the tab, and `eval` runs JavaScript in it. A Playwright or CDP script, including one a repo's own testing skill asks for, attaches to the same browser with `connectOverCDP` on the port `start` prints, so every capture comes from the one signed-in test profile. Signing in is the user's step: when a page shows a sign-in screen, ask them to run `browser.py login <url>` and sign in with a dedicated test account, then rerun. Never type a password or token yourself.

## Steps

1. **Find the run path.** For each app or service the task touches, have subagents look up how the team runs and tests it: the repo's `README`, `AGENTS.md`, and run scripts; docs and team guides (such as "running X locally against staging"); the environments (local, local against a staging backend, staging); the accounts, login, VPN, and feature flags it needs; where the behaviour is observable (browser network tab, console, observability, DB, CI, review bot). Done when each app has at least one candidate method, each with its source.

2. **Probe.** Take the most realistic candidate and run it: start the app, log in, reach the affected screen or endpoint, and capture one artifact of the **current** behaviour, the proof-of-life. When the user must act (log in, connect a VPN, approve access), ask them now and keep the session afterwards, so they log in once. When a step fails, follow the documented guide for it before trying the next candidate; a CORS or auth error is a step to solve with that guide, not a result. Done when a real proof-of-life artifact exists at a recorded path, or every candidate failed with its exact error.

3. **Propose.** Ask the user through `hitl`, in the `task-orchestrate/GRILL.md` question format, one question per app, with the proof-of-life capture as evidence:
   - the method: environment, how it starts, how the agent logs in and drives it;
   - the evidence form per kind of change (screenshot of the browser with DevTools, network request and response, console, `curl` with a DB readback, CLI output, CI or review-bot output);
   - the proof-of-life path, or the exact failure and what the user must supply;
   - each synthetic fallback the plan might need, named per scenario, for the user to allow or refuse.

   When the user has a different method in mind, grill them for it until every field above is filled. Done when the user has agreed to one method per app.

4. **Record** the agreed method as a `G` decision titled `Test method` (in a task pipeline, under `TASK.md` `## Decisions`, committed), with the proof-of-life path. Put the run recipe itself — how the app starts, its ports and seeds, and the exact command that captured the proof-of-life — in the task folder's `PROOF-OF-LIFE.md`, beside `TASK.md`: the parent names it by absolute path in the prompt of every child that must follow this method (plan, implement, test), because the guard hands a child only the paths its prompt names. Done when it is committed.

## Blocked while capturing

When a capture later fails inside the agreed method, raise it right away with the exact error and what you tried from the guide: ask the user through `hitl` as a `blocker` with the error as evidence, or, as a sub-session, report it as a `blocking` needs-human item in your session result. Keep working on everything else. Record the scenario `NOT OBTAINED` until then. A synthetic capture never stands in for it.
