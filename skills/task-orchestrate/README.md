# task-orchestrate

Entry point of the task pipeline. Give it a task, and it takes the task through three phases in a tracking repo: discover, plan, implement. Each phase loops in real Claude sub-sessions until it passes. First it proposes how the change will be tested, proves that method can capture real evidence, and waits for your agreement. You review discover and plan at a gate. Implementation runs on its own: review, testing with evidence, and merge requests with green pipelines. Then you get a final report.

## What it does

```
/task-orchestrate <task>                    main session: task folder + branch, test-method gate, then discover
  gate before discover: proposed test method + a real proof-of-life capture → you agree, or are grilled for yours
  └─ /task-phase <task-dir> <phase>         coordinator sub-session, one loop per unit:
       work      /task-discover | /task-plan (PLAN + SPEC) | /task-implement (test-first)
       test      /test-change            → before/after evidence (screenshots, video, API + DB): pass | fail (implement, before review)
       review    /review-change          → whole-plan review (plan) or two-axis review (implement): satisfied | changes (none for discover)
       MR        /raise-mr        → push, MR with uploaded evidence: raised | changes          (implement)
       babysit   /loop /babysit-mr → rebase, the automated reviewer round, comment evaluation, CI green: clean | changes (implement)
       fixes     the work session fixes: failures go straight to it; review threads and tester notes go to the reviewer, which accepts or rejects
       (one long-lived session per role per scope, no handoffs; no round cap, looping until the last step passes)
  └─ /loop /task-monitor <task-dir>         beside each coordinator, when TASK.md's Monitor decision is on: improves the pipeline skills live, never the task
  gate after discover: REPORT.html + COVERAGE.md + SCOPES.md → you review the map and approve the scope split
  gate after plan:     REPORT.html + grilling on the requirement and how to test it → TEST-PLAN.md → you
  final after implement: MR URLs, pipelines, evidence → you
  after you post MRs for human review: a /loop babysit watch per unit; reviewer comments → the unit's reviewer rules, then the implement loop again
/task-orchestrate <task-dir> approve …      next phase (or done)
/task-orchestrate <task-dir> <feedback>     same phase again; your feedback becomes the findings
```

- **Units:** discover runs as one unit and splits the task into deliverable scopes (`SCOPES.md`), usually one per task; plan and implement have one unit per scope, and a scope ships as one or more small MRs. Units run in parallel in the task worktree, each committing only its own files. A dependent MR stacks on its dependency's code branch, so nothing waits on a merge.
- **One task, one branch, one worktree (tracking repo only):** the task lives on branch `<task>` in worktree `../<tracking-repo>-<task>`. Every session runs there, so the task's context stays in one place and your main checkout stays on `main`. Units are folders with a base tag, so each review covers only its unit's files. Every commit is pushed to the task branch as it lands, so you can follow every round in `git log`. Code changes go on `<task>/P<NN>-<slug>` branches, one MR each, also pushed on every commit.
- **Main only at the end:** once every MR is merged, `task_git.py finish` merges the task branch into the tracking repo's `main` and pushes it. Nothing writes to `main` before that, and code repos' `main` only changes through their MRs.
- **Evidence:** every item is a before/after pair: the same scenario on the base commit and on the fix. Screenshots, video, and interaction recordings live only in the MR. The tracking repo keeps a manifest.
- **Gates:**
  - **Test method:** before any phase runs. Subagents find how the app is run and tested (README, docs, and team guides), start it, and capture one real artifact of today's behaviour. You agree the method, or the main session grills you for yours. It is saved as the `Test method` decision, and every later test and MR captures real evidence inside it; a synthetic stand-in only where you allowed it by name. Method in [`task-rules` TEST-METHOD.md](../task-rules/TEST-METHOD.md).
  - **Discover:** finds and maps, settles unknowns from chat, docs, and the issue tracker, and proposes the scope split. You review the map and approve the split, or point at what was missed.
  - **Plan:** where you are grilled on the requirement and its testing. The main session grills you round by round (method in `GRILL.md`), with a recommended answer for every question. Each round is posted to the session's thread (through `hitl`) and is also a local page (a view): answer with the chat-channel buttons, or call the options on the page and **Send to session**; the first answer counts. Topics are in `GRILL.md`. First the requirement: outcome, acceptance, scope, priority, security handling, the discoveries' open questions. Then how each feature is tested: scenarios, before state, evidence form, environment, data.
  - **Saving and looping:** answers are saved as `G` decisions in `TASK.md` after every round, so you can stop and resume. If the answers change anything, the plan phase loops once more. Feedback or disagreement at any gate, including the final one, runs that phase's loop again, with your points treated as requirements.
- **Security initiatives:** at the end of the plan phase, a child session runs [`one-pager-security`](../one-pager-security/README.md) and writes a one-page summary (`plans/ONE-PAGER.html`). It is refreshed once your grill answers are settled.
- **Right repo, right shell:** every child is spawned with a **scope** — the directory it runs in. An implement unit's test, review, MR, and babysit children run inside the code worktree they work on, so they start with that repo's `CLAUDE.md`, skills and conventions rather than the tracking repo's; the MR watch runs there too. The implement work child opens those worktrees in its first round, so it runs in the task worktree and is handed them by path; every other child runs in the task worktree too. Each repo is classified once, into the tracking repo's `repo-types.json` ([`repo-type`](../repo-type/README.md)), so no session works it out twice.
- **Real sessions, any OS:** every sub-session is a real Claude Code session on the backend you chose at install (`setup.py backend`). **Interactive** runs each child in a pseudo-terminal (ConPTY on Windows, `pty` on Linux and macOS), so `task_session.py list` and `task_session.py attach <task-worktree> <child>` let you watch any child live from any terminal and type into it (for example, to answer a permission prompt), like a tmux window. **Headless** runs each turn as `claude -p`, for plans that allow it; `attach` then follows the turn's log. A rate-limited turn waits and retries, a child stuck on a question for 20 minutes is reported `blocked`, and every child is terminated as soon as its turn is done (its next turn resumes it), so only working or waiting sessions stay open.
- **Cleans up after itself:** agents read code from one shared clone per repo, and temp worktrees and scratch go to the task worktree's gitignored `.tmp/`. A code worktree goes when its MR merges. Each phase ends with a cleanup that empties `.tmp/` and reports leftover files and strays. `finish` removes the task worktree, the code worktrees and the evidence, keeping anything with unsaved work.
- **Right skills per stage:** every session loads the skills its stage needs, from the table in `task-rules`: for example `observability` for telemetry in discover, test, and review; `mermaid-diagram` for diagrams in plans, reports, and MR descriptions; and TDD, diagnosis, and design methods where they apply. It also loads any matching skill installed in your environment, and reports what it loaded.
- **Detailed reports:** each phase report is what the next phase works from: a key finding per unit, a detail block per unit with evidence and what was tried, discrepancies, the review trail, and per-phase additions. The HTML is rendered by script and checked, never hand-written.
- **Logs for later:** every sub-session turn is saved as a readable transcript, `logs/<child>.<turn>.md`, with secrets redacted. The `adhd` mirror script appends the main session's messages, your prompts, and your `hitl` answers to `logs/main.md`. Logs are committed, so a later model can see how a result was reached, separately from `REPORT.md`.
- **Scripts:** session handling, git, worktrees, evidence, MR and CI mechanics run as scripts, so the model spends its thinking on judgement. Commits get `[ai-assisted]`, because your commit-msg hook can't prompt in an unattended session.
- **Delegation:** each session delegates per `task-rules/DELEGATION.md`. Every kind of track has a matching `task-*` agent type (`task-rules/scripts/agents.json`) and the reference files its brief names: `task-sweeper` for sweeps, `task-investigator` with `DIAGNOSE.md` for root causes, `task-approach-designer` with `DESIGN.md` for approaches, `task-code-changer` with `TDD.md` for code, and `task-evidence-capturer` for evidence.
- **Tracking:** each parent session records its children in a `SESSIONS.md` (session ID, scope, turn, status) and stays running until every child exits. A failed child gets one resume. If it fails again, it becomes a blocking item you can pick up with `claude --resume <id>`.
- **Context budget:** a session does at most 5 tool calls of its own legwork, and hands the rest to subagents.
- **Yours only:** posting MRs for human review, and approving and merging them. After you post, the orchestrator runs a `/loop` babysit watch per unit and feeds reviewer comments back through the implement loop, until every MR is merged or closed.

Folder layout and shared rules: [`task-rules`](../task-rules/README.md).

## Self-contained

The skills reference no outside skills or URLs, so an agent's context holds only what the pipeline uses.

## Requirements

- The `hitl` skill (the human-in-the-loop channel), set up: the test-method gate, the grill rounds, the phase gates, and the needs-human items are asked there.
- Every skill in the Install loop below, installed together.
- Your merge-request platform's MCP server, plus git access for cloning, plus its CLI logged in (`gh` for GitHub, `glab` for GitLab), for evidence uploads and MR watching. Any other host works in manual mode: the scripts print `MANUAL:` steps for you.
- A tracking repo with a `BIG_PICTURE.md`. Its `AGENTS.md`/`CLAUDE.md`/`README.md` can set the task folder location, report style, and commit convention; the defaults are in `task-rules`.
- `claude` on `PATH`. Sub-sessions run with `--permission-mode bypassPermissions --add-dir <task worktree>`, so a child reaches the task's own files wherever its scope puts it, and nothing else. `TASK_PERMISSION_MODE`, `TASK_MAX_PARALLEL`, and `TASK_STALL_MINUTES` change the defaults.
- Python 3.9+ (`py -3` on Windows, `python3` elsewhere; the docs write `py3`) and `git`. On Windows the interactive backend needs `pywinpty` (`setup.py pty` installs it). Run `py3 task-rules/scripts/setup.py check` to see what is missing.

## Install

```sh
npx skills add nghien-ot/skills -g
py3 <skills>/task-rules/scripts/setup.py check
py3 <skills>/task-rules/scripts/setup.py backend interactive   # or headless, if your plan allows `claude -p`
```

`observability` (telemetry), `mermaid-diagram` (diagrams), and `writing-design-spec` (UI
design sources) ship in this repo and install with it. The pipeline uses each when its
prerequisites are met (`OBS_CLI` for `observability`, a reachable design source for
`writing-design-spec`); leave any out if you don't use that surface.
