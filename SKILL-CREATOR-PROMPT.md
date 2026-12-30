# Skill-creator prompt

Paste the block below into `/skill-creator:skill-creator` (or any agent) to rebuild this
whole skill set from scratch, generically. It describes the architecture the skills encode;
the export's `skills/` tree is the worked reference.

---

Build me a generic, vendor-neutral **task-pipeline skill set** for Claude Code. It runs one
software task end to end — investigate, plan, implement, test, review, merge — across one
or more repos, using sub-sessions, and stops for me at three gates. No company or vendor
names anywhere; use plain generic nouns and `<angle-bracket>` placeholders.

## Shape

A flat `skills/<name>/SKILL.md` tree (plus a `README.md` per skill and sibling `*.md`
reference files disclosed behind pointers). Frontmatter has `name` (matching the directory)
and a `description` that front-loads the leading word and names one trigger per branch.
Keep each `SKILL.md` short; push branch-only detail into siblings.

## The pipeline

A **tracking repo** holds the task record; the **code** lives in per-spec worktrees cloned
beside it. One task = one branch + one worktree in the tracking repo. Units are paths, not
branches: a unit's base is tagged at HEAD so a review is `git diff <tag>..HEAD -- <paths>`.

Phases: **discover → plan → implement**, each a status in the task's `TASK.md`.

- **task-orchestrate** — the main session. Locates the task, agrees the test method, then
  runs one phase coordinator at a time in the task worktree, stops at each gate, and
  finishes when every MR merges.
- **task-phase** — coordinates one phase: loops each unit through work → review
  (for implement: work → test → draft MR → review → babysit) with no round cap, until the
  last step passes or a blocking decision needs the user, then writes the phase report.
- **task-discover** — maps every issue with evidence (functionality, security, scope,
  evidence), sweeping for what was missed. Decides nothing.
- **task-plan** — one discovery into a `PLAN.md` hub, `SPEC.md`, and `TEST-PLAN.md`, with
  risks and seams.
- **task-implement** — one spec, test-first, in its own code worktree and branch.
- **task-rules** — the shared rules every pipeline session loads: folder layout, branches,
  workspace, scripts, logs, loose coupling, handoffs, reports, needs-human items, the
  session-result block, and the skills-by-stage table.

Gates for the user: agree the test method before discover; review the discovery map; a
**grill** at plan (interview to a design tree until the frontier is empty). After implement
comes a final report.

## Support skills

- **test-change** — runs the suites and captures real before/after evidence, checked by an
  independent blind verifier; a UI unit with a design source also gets a visual audit.
- **verifiable-evidence** — every reported result carries a screenshot, recording, or
  pinned link the reader can open.
- **review-change** — reviews a change on two axes: its spec and the repo standards.
- **receive-review** — rules on findings, fixes the accepted ones, commits.
- **raise-mr** — creates or updates a merge request whose description proves the change.
- **babysit-mr** — under `/loop`, rebases, watches CI, and evaluates every comment against
  the code with a confidence score.
- **spawn-session** — starts, messages, and waits on other sessions: main sessions, and
  tracked pipeline children with scopes, handoffs, and close-out rules.
- **repo-type** — a repo's type and dev-shell persona, looked up once and recorded.
- **task-monitor** — watches a running phase and improves the pipeline skills themselves.
- **task-ask** / **task-cmd** — answer a question from the task record; pick a task and an
  action and relaunch.
- **observability** — metrics, logs, traces, monitors, and dashboards through your vendor's
  CLI (`OBS_CLI`), read-first with checkpointed writes.
- **service-log-correlation** — follows one request or failure across services through logs.
- **unknown-concept-research** — finds what an unknown internal term means from sources.
- **one-pager-security** — a one-page summary of a security initiative, written at the plan
  gate.
- **skill-management** — rules for creating, revising, and pruning skills.
- **mermaid-diagram** — small diagrams that always render, for plans and reports, with a
  cross-platform check script.
- **writing-design-spec** — an evidence-linked UI design spec from a design source.

## Conventions to keep

- **Human in the loop** through a chat-channel skill (`hitl`): every question, choice,
  approval, and needs-human item goes there, with evidence links and buttons, and the
  answer comes back through a wait. State a compact CLI contract (`ask`, `wait`, `resolve`,
  `cancel`, `sessions`, `status`).
- **Response shaping** (`adhd`): lead with the next action, number steps, cap lists at five.
- **Delegation budget**: a session makes at most ~5 of its own tool calls, then hands
  legwork to subagents and keeps only the conclusion.
- **Needs-human items**: one line each, `[blocking|advisory] <id>: <question>. Options: a/b.
  Recommend: a, because …`, rolled into the phase report.
- **Evidence outside every repo**: before/after pairs in a dedicated evidence folder, with
  a SHA-256 manifest.
- **Views**: status, plans, reports, and gates render as one self-contained HTML page from
  short Markdown, served on `127.0.0.1`, and a choice made on the page returns to the
  waiting session.
- **Scripts** for the mechanical steps (worktree/git, evidence, brief, guard, serve,
  render), each printing `usage` and `KEY: value` lines.

## Build order

`task-rules` first (the shared vocabulary and layout), then the phase workers, then the
orchestrator, then the support skills. Give each skill a `README.md` and a row in a root
skills table. End every step on a checkable completion criterion. Write no comments in the
scripts; keep the docs comment-free of implementation narration.

If I already have the exported `skills/` tree, use it as the reference for wording and
structure, and generalise anything that still names a company, vendor, model, or person.
