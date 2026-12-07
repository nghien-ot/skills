---
name: verifiable-evidence
description: Proof of work that other agents and people can verify: screenshots, screen recordings, and links showing what you built, changed, or tested actually works. Use before you report work as done, hand it to another agent, raise or update an MR, or ask the user to approve, and when you build on someone else's reported result.
---

# verifiable-evidence

Work is done when someone else can see it working without trusting you. Every piece of work you report (an implementation, a fix, a config or data change, a test run, a deploy, a ticket or doc update) carries **proof**: a screenshot, a screen recording, or a link that another agent or a person opens and sees the result in.

"Tests pass", "deployed", "fixed", "N/N passed", or a summary is the claim. The proof sits beside it.

## Proofs

1. **Screenshot** of the real system showing the result: the page in the changed state, the console or DevTools with the request, the terminal with the command and its output, the platform UI (your merge-request platform, your observability tool, your other platform consoles). Full frame, labelled with what it shows, the URL or command, the time, and the SHA. Capture browsers through `browser.py` (`shot`, `console`, `devtools`) of the `task-rules` skill, and confirm the image shows the result with a `task-image-reader` subagent (`look.py` prints the prompt) before you cite it.
2. **Screen recording** for behaviour that unfolds over time or that a user drives: a flow, loading and retries, an interactive CLI. In a browser, a headless Playwright script with `recordVideo` gives a `.webm`; for the whole screen, `screencapture -v -V<seconds> <file>.mov` on macOS (Screen Recording permission), or `ffmpeg -f gdigrab -i desktop -t <seconds> <file>.mp4` on Windows, or `ffmpeg -f x11grab -i :0 -t <seconds> <file>.mp4` on Linux. Keep it to 10 to 30 seconds, and check a mid-run still is neither blank nor an error page.
3. **Link** to the place the result lives: the commit or MR at its SHA, the CI pipeline or job, the deployed page, the workflow run, an observability query with its time range, the chat, issue, or doc post, an uploaded file. Pin it (SHA, version, time range) so it cannot drift, open it in this session, and confirm it shows the result.

Pick the form that shows the result most directly; behaviour a user sees wants a screenshot or recording, and a result that lives in a system wants its link. Pasted output may sit beside a proof as a readable copy.

Credentials, tokens, cookies, OTPs, and signed-URL parameters stay out of every proof; everything else stays in frame.

## Where the proof goes

The proof must reach its reader. A local path works only for the user at this machine. For an MR, your chat channel, your issue tracker, or an agent elsewhere, upload it where they read: the MR description through a merge-request-platform upload, the HITL thread, the ticket. Under the task pipeline, capture and store it as `task-rules/EVIDENCE.md` prescribes (before/after pairs, outside every repo).

## Work you receive

A sub-session's "done", another agent's report, a reviewer's finding, or a teammate's "it works" is a claim too. Open its proof before you build on it or relay it. When there is none, ask for it, or capture it yourself. A claim about how a language or library behaves is proven by the docs for the version the repo pins plus a run that shows it.

## Done

Done when every piece of work in the outgoing report has a proof its reader can open, and you have checked that each proof shows the result. Anything still without proof goes out marked `unverified`, naming the capture that would prove it.
