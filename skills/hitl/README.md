# hitl

Human-in-the-loop: ask the user a question, decision, approval, or confirmation, and get
the answer back in the same session — from a chat channel or the terminal, whichever they
are at.

## What it does

Defines the contract for putting anything that waits on the user into a per-session thread,
with evidence links and answer buttons, and returning the answer to the waiting session.
It is transport-agnostic: you implement the CLI over whatever you have (a Slack or Discord
bot, a local file, a terminal prompt).

## Requirements

A `hitl` command on your `PATH` implementing the CLI contract in `SKILL.md`:
`ask`, `wait`, `resolve`, `cancel`, `sessions`, `status`. The pipeline calls it by name.

## Install

```bash
npx skills add nghien-ot/skills --skill hitl -g
```

## Notes

This is the generic stand-in for whatever human-in-the-loop bot you run. The task pipeline
sends its gates, grill rounds, needs-human items, and pickers through it, and reads answers
back through `hitl wait`. If your bot uses different verbs, keep the semantics and update
the references in the task skills.
