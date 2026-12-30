# verifiable-evidence

Makes agents prove their work with artifacts other agents and people can open and check: screenshots, screen recordings, and links.

## What it does

- **Proof beside every result.** An implementation, fix, config change, test run, deploy, or ticket update is reported with proof, not just "done" or "tests pass":
  - a **screenshot** of the real system in the changed state (page, DevTools, terminal, your merge-request platform, your observability tool, your platform UI), labelled and checked;
  - a **screen recording** for flows and behaviour over time (Playwright `.webm`, or the platform's screen recorder);
  - a **link**, pinned to a SHA, version, or time range, to where the result lives: MR, pipeline, deployed page, workflow run, dashboard, post.
- **Proof reaches the reader.** It is uploaded where they read (MR description, chat thread, ticket), not left as a local path; chat posts go only to a destination you authorized. Each proof frames the result and its context (URL, time, SHA) and leaves out unrequested or sensitive data.
- **Work received is checked the same way.** A sub-session's "done", another agent's report, or a reviewer's finding is opened and verified before anyone builds on it.
- **Anything unproven is marked `unverified`**, naming the capture that would prove it.

## Requirements

None. Browser captures use the `browser.py` and `look.py` scripts of [`task-rules`](../task-rules/README.md) when it is installed; full-screen recording uses the platform's recorder (`screencapture -v` on macOS, `ffmpeg` with `gdigrab` on Windows or `x11grab` on Linux).

## Install

```sh
npx skills add nghien-ot/skills --skill verifiable-evidence -g
```

A skill loads only when the agent decides to, so add a one-line rule to your global agent instructions pointing every session at it.
