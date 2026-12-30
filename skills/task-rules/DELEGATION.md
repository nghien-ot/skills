# Delegation

Read before a session's first delegation to a subagent or an offload (`task-rules`, Delegation budget).

How a session hands legwork to subagents (Agent tool) within the delegation budget. Sub-sessions are a different layer; see the `spawn-session` skill.

## Runbook test

If you could write down the exact steps for someone else to follow, delegate the work instead of doing it.

A session keeps only:
- decisions that can't be written down yet;
- integration and contradiction-resolution across tracks;
- its own report or review;
- mutations while the decision is still open.

Once that decision is settled, the mechanical rest is delegated, even when it is irreversible or ordered, because the brief carries the order and any authorization the user has already given. When a runbook exists, the brief carries it verbatim: commands, selectors, abort conditions, known failure modes.

## Execution map

Before the first substantial tool call, write two buckets in your reply (it lands in your session log):
- **delegated tracks**: every independent read, search, implementation, test, diagnostic, poll, or review;
- **session-only work**: decisions, integration, report.

Then:
1. Split by independent concern, repo, layer, or write scope.
2. Launch every unblocked track at once, in one message.
3. Use sequential waves only for real dependencies.
4. Run waits and polling in background agents.

A child session's turn ends only when its background agents have reported: a turn that ends while they run is recorded `abandoned` or `failed`, and a notification cannot wake it. Block on them with polling calls (see Waiting agents) until each result is in hand.

Refresh the map when scope changes. Never run a track yourself that is already delegated. Your follow-up stays one narrow check, made to resolve a contradiction. A track that reports nothing is the exception: re-brief it once; if it still reports nothing, run it yourself and say so in your report.

**Enumerate, then fan out.** For the same judgement over many items (threads, files, call sites, jobs), list the items cheaply first, then shard them across agents: 5–8 small items or 1 large item per agent, all returning the same output shape. A shared code-host or chat token caps concurrency at about 5 agents, and every brief carries the retry-after rule.

## Reference sets by track

Spawn each agent with the `task-*` type from its row. Each type (`scripts/agents.json`, injected into every child) fixes its model and tools and carries the subagent rules: no spawning, reads limited to its brief, answers in the brief's shape. A `fork` copies your whole context into the agent, so it is for a continuation of your own reasoning, never for legwork. Any other type, `general-purpose` included, carries none of the subagent rules, so its brief states them, along with the refusal rule in `task-rules` (Session result).

Brief each agent with every path it needs, by absolute path: the code, the files, and the method and skill files for its track (the Skills by stage table in `task-rules`). In a child, an agent's reads are limited to the paths its brief names, so a path left out is a path it cannot read. Only the text of the brief that spawned the agent counts: paths listed in a shared context file it points to, or shortened (`…-P01b`, `$W/x`), are refused, so paste the full list into every brief. A path sent later by message stays refused too, so spawn a fresh agent whose brief names it. When agents running side by side share a database, stack, or server, every brief names what is shared and each script that resets or changes it, and lets an agent run those only while it holds the desktop turn (or another lock the briefs name): one agent's reset silently voids the others' runs. The two-axis review (`review-change/CODE-REVIEW.md`) and the plan-gate grill stay with the session itself, because they run their own agents or need the user.

| Track | Agent type | Reads | The brief also carries |
|-------|-----------|-------|--------------------|
| Code search and coverage sweeps (discover) | offload, or `task-sweeper` when the sweep needs judgement | — | the shared clone paths and their `HEAD`, the queries, a positive control; your merge-request platform's MCP tool names (loaded with ToolSearch) only for MRs, pipelines, or repos not cloned |
| Issue investigation (discover) | `task-investigator` | `DIAGNOSE.md` phases 1–2 for broken behaviour; `<task-rules>/../service-log-correlation/SKILL.md` when the failure crosses services | the issue, the four parts to establish, the clone paths |
| Observability data (any phase: discover checks, test evidence, MR checks) | offload when the brief names the exact queries; `task-observability-analyst` when the agent must design them | `<task-rules>/../observability/SKILL.md` and its `METRICS.md`; reads only unless the brief carries the user's authorization | the exact question, site, time window, and the positive control to report |
| Diagram for a report, plan, or MR description | `task-diagrammer` | `<task-rules>/../mermaid-diagram/SKILL.md` | the one question the diagram answers, and the facts it draws on |
| Report extraction (phase report) | offload | `<task-rules>/REPORTS.md` | a batch of 5–8 unit IDs with their unit files, reviews, and logs; returns each unit's detail tables with numbers, windows, IDs, and queries copied exactly, in the shape REPORTS.md gives |
| Reading logs, transcripts, handoffs, or a long file for the facts a step needs (warm start, any phase) | offload | — | the question, the exact paths, the output shape |
| Approach design (plan) | `task-approach-designer` | `DESIGN.md` | the discovery file and the recorded decisions |
| Code change in one worktree (implement, fix rounds) | `task-code-changer` | `TDD.md`; `DIAGNOSE.md` phases 3–6 for a bug fix | worktree, branch, base SHA, owned paths, seams from `SPEC.md`, and the commit-and-push rule in `TDD.md`; for UI, the repo's design system or the design source |
| Evidence capture (test) | `task-evidence-capturer` | `EVIDENCE.md`, `TEST-METHOD.md` | both worktrees, the scenario, target paths, `evidence.py`, and `browser.py` for anything in a browser |
| Evidence verification (test) | `task-image-reader` subagent, blind to the rationale | `EVIDENCE.md` (Storage) | the pair and the story only |
| Review axis (review) | `task-review-spec` and `task-review-standards`, blind to the rationale | — | the axis brief from `CODE-REVIEW.md` |
| Trace reading (babysit) | offload | — | `mrstate.py ci-trace` for the failed jobs, the exact SHA; returns the failure class per job; read only |
| Thread evaluation (babysit) | `task-thread-judge` | `babysit-mr/THREADS.md` | the threads from `mrstate.py threads`, the worktree at the head SHA, the recorded decisions; returns per thread the claim, verdict, confidence, evidence, and action |
| Fresh read of a document (one-pager, report) | `task-fresh-reader` | — | the one document's path |
| Question about an image | `task-image-reader` | — | the prompt `look.py` prints |
| Docs or primary-source research | `task-researcher` | `<task-rules>/../unknown-concept-research/SKILL.md` for an internal term | the question and the sources to start from |

## Offload

A track that is simple but reads a lot (sweeps, log and trace reading, extraction, running given queries) goes to an **offload**: a sub-session that keeps the volume in its own context rather than the parent's. A subagent's work lands in the parent's context, which is why an offload is a sub-session and not an `Agent` call.

- Run `py3 <task-rules>/scripts/task_session.py run <own> offload-<topic>-<n> <scope> "<brief>"` in the background, with `<own>` = `<task-dir>/<phase>/offload/<unit>` (`<task-dir>/offload` for the orchestrator). Its own folder gives it its own parallel slots, so it never waits on yours. The completion notification brings its result lines; skip the handoff turn.
- The brief is self-contained and bounded: one question, the exact paths, clones, or queries, the output shape and a word cap, and a positive control. It ends: "Write the answer to `$TASK_OWN/out/<topic>.md`; end with the session-result block (`STATUS:`, `REPORT:` naming that file, `NEEDS-HUMAN:`, `SKILLS:`, `SUMMARY:`)."
- The offload reads anything but writes only to its `out/` folder (`read_only` in `profiles.json`); images go through `look.py` like everywhere else.
- Read the REPORT file, check its positive control, and spot-check one item before you rely on it. A wrong or empty answer goes back to the offload once with the gap named, then to a `task-*` subagent.

## Isolation

Code: give each write scope its own code worktree; never put two writing agents in the same code worktree at once. Tracking files: every session shares the task worktree and writes only its unit's paths (`task-rules`, Branches and commits), committed through `task_git.py commit "$TASK_WORKTREE"`. A brief names the worktree, branch, base SHA, owned paths, and integration contract. Read-only agents may overlap only when that overlap is a deliberate independent check.

## Warm start

Before briefing, consult the durable packet: the artifacts, `logs/`, `handoffs/`, and the session tables in the task folder. Don't send an agent to rediscover an established fact unless it may be stale or contradicted, or you want it verified independently; when you do, say why in the brief. Check that resources the packet names still exist (`git worktree list`, path tests). A missing one is recreated at its recorded SHA, and any difference is reported. When an agent returns, write the decision-relevant facts into your artifact or log before starting dependent work, and pass them forward.

## Brief contract

Every brief states:
1. the objective, with exact paths, repos, SHAs, URLs, or IDs (never placeholders);
2. what to inspect or edit, and what is out of scope;
3. the output shape and a size budget (e.g. "max 8 bullets: files, result, evidence, blockers; no long logs");
4. the proof required: paths, commands, focused error lines;
5. the decision the result supports;
6. the warm-start facts, plus an instruction to trust them unless contradicted;
7. every path it must read, by absolute path: the files from the table above and the code or artifacts it works on, including every target and reference repo it will inspect (a repo you leave out is refused by the guard and the unit ends `blocked`), and its scratch dir `$TASK_WORKTREE/.tmp/scratch`;
8. for any check that may report absence, a **positive control**: one expected-true finding from the same source and method;
9. the `task-rules` Workspace rule.

## Waiting

Long waits (CI, reviewers, humans) belong to a sub-session running under `/loop`, as `babysit-mr` does, not to a subagent. When a subagent must wait anyway:

### Waiting agents

A background agent with no tool output for about 600 s is killed. A delegated wait therefore polls every 30 s or less, one tool call per poll, prints a one-line status each time, and stops at a stated cap. On a stall or network failure, resume the same agent with `SendMessage` and the delta; start a fresh one only if the resume fails. A slow agent is not a reason to take its track over.

### Waiting on your own agents

An agent can stop without reporting: it goes idle, and no notification reaches you. While a background agent does more than about 10 minutes of work that writes files, keep one `Monitor` on its output folder that prints a line only when no file has changed for 7 minutes, and re-arm it when it expires. When it prints, or before you report the agent as still running, compare the agent's state (`ListAgents`) and its newest file with the clock. If it stopped early, resume it with only the steps whose output is missing.

## Adjudicating results

Reconcile contradictions, separate verified facts from inference, and synthesize the results; don't paste the reports. When a check was too weak, make the check stronger (a tighter brief, a blind verifier) instead of redoing it yourself. An all-negative result ("not found", "no matches") is unresolved until its positive control holds. A filtered absence proves only "none matching this filter". Before you finish, confirm the delegated scopes cover the whole task, and name any gaps.
