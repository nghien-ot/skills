# one-pager-security

Writes the one-page summary of a Security Initiative from the task's own record, for a human reviewer.

## What it does

- Runs as a child session of [`task-orchestrate`](../task-orchestrate/README.md) at the end of the plan phase, for a task that is a security initiative. The model decides from the task record whether it is one, and asks you only when that is ambiguous.
- Follows the template in `TEMPLATE.md`: header (owner, go-live, effort), problem and attack surface, proposed solution, success metrics, verification and evidence, rollout and delivery.
- Adapts the `doc-coauthoring` workflow: context from the task folder (discoveries, plans, risks, test plan, your grill answers), drafting section by section, and a fresh-reader test before the page is final.
- Keeps it to one page in plain words, with sources in a closing line, never real sensitive values, and `TBD:` plus a needs-human item for anything the record lacks.
- Writes `plans/ONE-PAGER.md` and `plans/ONE-PAGER.html` in the task folder. Publishing it as a shared document is an outward action and happens only when you ask.

## Standalone

Run `/one-pager-security [<sources>]` with tickets, documents, MRs, or a description of the issue and its fix. It writes `ONE-PAGER.md` and its HTML to the folder you name, else to `~/.cache/agent-work/one-pager/<slug>/`. Details: [`task-rules/STANDALONE.md`](../task-rules/STANDALONE.md).

## Requirements

- The [`hitl`](../hitl/README.md) skill, for standalone questions the sources cannot settle.
- Install it with [`task-rules`](../task-rules/README.md), which holds its shared scripts and rules; for pipeline use, alongside the other task skills (see [`task-orchestrate`](../task-orchestrate/README.md#install)).
