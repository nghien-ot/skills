---
name: one-pager-security
description: Use when writing a Security Initiative one-pager for a security fix, because reviewers need its problem, change, and success check in two minutes.
---

# one-pager-security

Input, in the pipeline: `<task-dir> [feedback] [<handoff>]`. Load the `task-rules` skill, then the skills its Skills by stage table lists for this session first. You run in the task worktree and commit only `plans/ONE-PAGER.md` and `plans/ONE-PAGER.html`. The output follows the Security Initiative template in [`TEMPLATE.md`](TEMPLATE.md) and reads cleanly to a reviewer with no pipeline knowledge. Delegate the record reading as `DELEGATION.md` describes. With no task folder in the input, you run standalone: read `STANDALONE.md` in the `task-rules` skill directory (beside this one) and this skill's `## Standalone` section, which replace the pipeline paths below.

## Steps

1. **Qualify.** Decide from the record whether the task is a security initiative: a security issue in the team's own products or portals (sensitive data such as secrets, tokens, or PII exposed, or an access gap) whose fix the team owns and delivers. Signals: the statement and discoveries are security findings, the plans change the team's own code or telemetry, and no central programme owns delivery. A `G` decision or the user saying so settles it. Three outcomes:
   - **Yes:** continue.
   - **No:** end `STATUS: done` with `SUMMARY: not a security initiative, <reason>` and write nothing.
   - **Ambiguous** (for example a security finding owned by a central team, or a mixed task): end `STATUS: blocked` with one `blocking` needs-human item asking the user, with your recommendation, and write nothing. Ask only when the record cannot settle it.

   Done when the outcome is yes, or the question or the no-reason is written.

2. **Gather context.** Read the record in this order: `TASK.md` (statement, `## Decisions`, `## Feedback`), `discover/REPORT.md` and the discoveries, `plans/REPORT.md`, and each plan's `PLAN.md`, `## Risks`, and `TEST-PLAN.md` `## Evaluation`; then `logs/main.md` for the user's grill answers. For each template field, collect the fact, its number with scope and window, and the file it came from. List the gaps as numbered questions, each with your recommended answer. Done when every template field holds a sourced fact or a numbered question.

3. **Draft section by section.** Start with the section that has the most unknowns (usually 2) and finish with the header. For each section: list the candidate points the record offers, keep those that answer the section's question in `TEMPLATE.md`, draft, then edit in place with surgical edits instead of rewriting the page. Writing rules:
   - one page: about 450 words, so a reviewer can read it in two minutes;
   - plain words, no pipeline IDs (`D02`, `P01`, `G-3`) in the prose; they go in the closing `Sources` line;
   - every number carries its scope and window, and every claim of "fixed" or "zero" names how it is checked;
   - sensitive values never appear: describe their kind (token, signed URL, phone number), never an example from real data;
   - a fact the record lacks reads `TBD:` plus its question, never a guess.

   Done when each section answers its template question within the page budget.

4. **Test with a fresh reader.** Predict 5–10 questions a reviewer would ask: what happened, who or what is exposed, what changes, how we will know it works, when, who signs off, what could block it. Give a `task-fresh-reader` subagent only the one-pager path and each question. It answers, then lists ambiguities, assumed knowledge, and contradictions. Fix every gap and repeat, up to three rounds. Done when the reader answers correctly and surfaces nothing new.

5. **Publish to the task folder.** Write `plans/ONE-PAGER.md` with the template header, the five sections, a `Sources` line, and an `Open questions` list; render it with `py3 <task-rules>/scripts/report_html.py plans/ONE-PAGER.md`; commit both with `py3 <task-rules>/scripts/task_git.py commit "$TASK_WORKTREE"`. Every `TBD:` also becomes a needs-human item (`blocking` when go-live, owner, or a success threshold is missing; otherwise `advisory`). Done when both files are committed and pushed.

In `feedback` mode the user's answers are in `TASK.md`: fill the matching `TBD:` fields, then repeat steps 3–5 for the sections they touch.

Publishing the page as a shared document is an outward action. Offer it in your summary and do it only when the user asks.

End with the session-result block, `REPORT: plans/ONE-PAGER.md`.

## Standalone

Input: `[<sources>]`: tickets, documents, MRs, or a description of the issue and its fix.

- **Record:** the sources the user gives, plus what subagents find from them, stand in for the task record in steps 1 and 2. Ask the user through `hitl` what they cannot settle.
- **Publish:** write `ONE-PAGER.md` and its HTML to the folder the user names, else to `~/.cache/agent-work/one-pager/<slug>/`, and give the user both paths. Open questions go in the page and your summary, not into needs-human items.
- **Feedback:** in `feedback` mode the user's answers come in the conversation.
