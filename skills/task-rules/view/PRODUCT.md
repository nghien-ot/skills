# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

One engineer (the repo owner) running the task pipeline: Claude Code sessions that discover, plan, and implement a task across repos, with sub-sessions on a watchable session backend. They read these pages on a laptop browser, between terminal turns, to decide a gate, pick between options, check status, or review a phase report, then answer the session.

## Product Purpose

Task views: everything a task session would otherwise dump as terminal text that has shape (options and decisions, phase reports, status and answers, plans and comparisons) is rendered as one HTML page the user reads at a glance. Success is a decision made from the first screen, with every fact one click from its evidence.

## Positioning

The page is written by an agent, not a person: the session writes short Markdown with a few typed blocks, one renderer turns it into the page, so every view is consistent and costs the session almost no tokens. A choice made on the page goes straight back to the waiting session.

## Operating Context

- Rendered by `task-rules/scripts/report_html.py` from Markdown; served on 127.0.0.1 by `py3 task-rules/scripts/serve.py`, which prints the full URL the session gives the user.
- Views live in the task folder and are committed with it; reports are `REPORT.md` / `REPORT.html` per phase, structured by `task-rules/REPORTS.md` (verdict and number tiles first, units table, collapsed unit blocks, short tail).
- Vocabulary: task, phase (discover, plan, implement), unit IDs (`D06`, `P03`, `S02`), gate, needs-human item (`blocking` / `advisory`), status words (done, running, pending, blocked, unverified), severity (critical, high, medium, low), MR, evidence pair (before / after).
- Answers: an option on the page is picked by click; the page sends the choice to the waiting session and also copies the exact reply text for pasting into the terminal.

## Capabilities and Constraints

- Self-contained single HTML file: inline CSS and JS, no network loads (fonts, scripts, images all local or inline); `verify_report.py` checks this.
- Python stdlib renderer; the session never writes HTML by hand.
- Typed blocks today: tiles, chips from status/severity words, collapsible unit blocks, filterable long tables, Mermaid diagrams as inline SVG (`mmdc`, or `npx` mermaid-cli on a local Chrome-family browser). Options/choices is new.
- Light and dark, following the system theme with a remembered toggle.
- Must print legibly.

## Evidence on Hand

Real task reports exist only inside task folders; demonstration content for design is synthetic and labelled so.

## Product Principles

- The first screen decides: verdict, numbers, and the choice in front of the user before any detail.
- One fact per cell, every fact with its pointer; detail collapses, never disappears.
- The recommendation is visible but never pre-selected for the user.
- Same renderer, same look, for every view kind.

## Accessibility & Inclusion

Keyboard-operable options and disclosure; status never carried by colour alone (the word stays in the chip); contrast holds in both themes.
