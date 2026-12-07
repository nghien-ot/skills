# adhd

Shape every response so a reader with ADHD can act on it: the next action first, numbered
steps, lists capped at five, state restated each turn, one next action to close.

## What it does

Loads a small set of presentation rules that run on every reply for the session. It changes
shape, not content: analysis stays complete, only the ordering and framing change.

## Requirements

None. The optional **mirror** — a background script that posts each reply to your chat
channel or appends it to a log file — is yours to supply; the skill documents the CLI
contract it expects (`flush`, `log <file>`, `status`) but works without it.

## Install

```bash
npx skills add nghien-ot/skills --skill adhd -g
```

## Notes

The task pipeline uses two things from this skill: the shaping rules, and the mirror's
`log <file>` to append the main session's messages to the task's `logs/main.md`. If you run
no mirror, the pipeline still works; the main-session log is simply empty.
