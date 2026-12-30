# Diagnosing broken behaviour

Use this for a bug, a failure, or a performance regression. Discover runs phases 1–2 only, because reproducing an issue is mapping it. The implement session runs phases 3–6 when it fixes it, in its first round or a fix round.

Redact every secret in the commands, output, and artifacts you show (`<REDACTED>`). Build loops against environment variables, so credentials stay out of what you show.

## 1. Build a feedback loop

With a **tight** pass/fail signal that goes **red** on this bug, the cause will be found. Try, in roughly this order:

1. a failing test at whatever seam reaches the bug;
2. a `curl` or HTTP script against a running dev server;
3. a CLI run with a fixture input, diffed against a known-good output;
4. a headless browser script (Playwright) asserting on the DOM, console, or network;
5. a replay of a captured request, payload, or event log;
6. a throwaway harness that runs the bug's code path with mocked dependencies;
7. a property or fuzz loop, for "sometimes wrong";
8. a bisection harness (`git bisect run`), when the bug appeared between two known states;
9. a differential run, the same input through the old and new versions.

Then tighten it: faster (narrow its scope), sharper (assert the exact symptom), deterministic (pin time, seed randomness, isolate the filesystem and network). For a flaky bug, raise the reproduction rate until it is debuggable.

Done when you can name one command you have already run that drives the real code path, asserts the user's exact symptom, gives the same verdict every run, and finishes in seconds. When no loop is possible, say so, list what you tried, and record what access or artifact would make one possible. That becomes a needs-human item; don't hypothesise without a loop.

## 2. Reproduce and minimise

Run the loop and watch it go red with the symptom the task describes, not a nearby one. Then cut inputs, callers, config, and steps one at a time, rerunning after each cut. Done when every remaining element is load-bearing. Discover records the loop command, the minimal repro, and the symptom in the discovery file.

## 3. Hypothesise

Write 3–5 ranked, falsifiable hypotheses before testing any: "If X is the cause, changing Y makes the bug disappear." A hypothesis without a prediction gets discarded or sharpened.

## 4. Instrument

Each probe tests one prediction and changes one variable. Prefer a debugger, then targeted logs at the boundaries that tell hypotheses apart. Tag every debug log with a unique prefix (`[DEBUG-a4f2]`). For performance: measure a baseline first, then bisect.

## 5. Fix with a regression test

Turn the minimal repro into a failing test at a seam that exercises the real bug pattern. Watch it fail, apply the fix, and watch it pass. Then rerun the phase 1 loop on the original scenario. If no correct seam exists, that is itself a finding: record it.

## 6. Clean up

The original loop no longer reproduces the bug, the regression test passes (or the missing seam is documented), a grep for the debug prefix comes back empty, `browser.py close` has closed any tab the loop opened, and `docker ps` shows no container left running from the loop. State the confirmed hypothesis in the commit message.
