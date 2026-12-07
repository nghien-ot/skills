---
name: hitl
description: Human-in-the-loop. Every question, decision, approval, confirmation, or hands-on action you need from the user goes to your session's thread in a chat channel, with evidence links and answer buttons, and the answer comes back to you. Use whenever you would ask the user anything, in place of AskUserQuestion, and when you start a session that may need the user while they are away.
---

# hitl

A thin, transport-agnostic wrapper for asking the user something and getting the answer back. The pipeline assumes a CLI named `hitl` with the contract below; you implement it over whatever transport you have (a chat bot, a local file, a terminal prompt). The point is the contract, not the transport.

The user answers from the channel or the terminal, whichever they are at; often they are away from the terminal. Each session owns one thread. Whatever the user does there (a button, **Answer in words**, a plain reply) comes back to you through `hitl wait`.

## What goes through hitl

Anything that waits on the user: a question, a choice between options, an approval or confirmation (destructive or outward-facing actions included), a needs-human item, a gate or grill round, a picker, a login, password, or MFA prompt they must finish, an access request, or ambiguous scope. When a message to the user would end on a question, that question goes through hitl.

In the task pipeline, only the session that talks to the user asks: `task-orchestrate`, `task-ask`, `task-cmd`, or a standalone run. Sub-sessions keep raising needs-human items in their session-result block for the parent.

## CLI contract

- `hitl ask` — post one question. Flags: `--title` (one line), `--body` (at most five lines that let the user decide from the channel alone: what it is, what was found, why it needs them now, what each option leads to), `--option "id|label|detail"` (slug ids), `--recommended <id>`, `--key <ID>` (the pipeline item ID the answer belongs to), `--kind question|decision|approval|action|blocker`, `--advisory` (continue on the recommendation meanwhile), `--spec <json>` (several related fields in one message). Prints `ID:` and `URL:`.
- `hitl wait --session <key>` — block until an answer. On exit 0, stdout is `EVENT: answer`, `QUESTION: <id>`, then `<key>: <option id>` and/or `note: <text>`; or `EVENT: message` with free text the user wrote in your thread.
- `hitl resolve <id> --reply "<text>"` — close a question answered elsewhere (for example, typed in the terminal).
- `hitl cancel <id> --reason "<why>"` — close a question that stopped mattering.
- `hitl sessions` — list threads. `hitl status` — whether the transport is up.

## Ask

1. **Evidence.** Link every claim the question rests on: the report, the MR, the dashboard, a permalink. A local path or a `127.0.0.1` URL does not open from the channel, so put the key line from it in the body instead.
2. **Post** with `hitl ask`, one question per item, its options and recommendation as buttons, and the item ID as `--key` when there is one.
3. **Ask in the terminal too.** Print each question in full: title, the same context as the body, the options numbered with the recommended one marked, and the channel URL. A user at the terminal answers with a number, an id, or words.
4. **Wait.** Run `hitl wait --session <key>` in the background, then end your turn. For an advisory question, keep working instead.
5. **Close the loop.** The first answer counts, from either side. When it comes from the terminal, run `hitl resolve <id> --reply "<their answer>"`. When a question stops mattering, `hitl cancel`.

Done when every question you asked is answered, resolved, or cancelled, and you have acted on each answer.

## Messages from the thread

The user can also write to your session from its thread at any time, not only to answer a question. Treat each as the user's words typed to you, with the same weight as a terminal message. An attached file line is a file they shared, usually a screenshot: read it before you act. "Interrupted" means stop the current work and wait for their next message.

## Keep the thread

Key the session to a stable id (for example `$CLAUDE_CODE_SESSION_ID`) and carry it through any context summary, so questions stay in one thread across a `/clear`.

## When hitl fails

If the transport is down or unauthenticated, ask in the terminal this once, and say in one line what is broken (`hitl status`).
