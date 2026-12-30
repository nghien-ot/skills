# Task pipeline skills

Agent skills that take one software task from start to finish: investigate, plan, implement, test, review, and merge. A task can span several repos. The work runs in sub-sessions, and the pipeline stops for you at a few gates. It runs on **Windows, Linux, and macOS**. It works with **GitHub**, with **GitLab**, and with any other git host in manual mode.

Read [`SECURITY.md`](SECURITY.md) before you use it: the pipeline runs agents that push code and post comments in your name.

## Install

```bash
npx skills add nghien-ot/skills -g
```

To install only some skills, add `--skill task-rules --skill task-orchestrate …`. Without `-g`, the skills install into the current project only.

Then run the one-time setup:

```bash
py3 <skills-dir>/task-rules/scripts/setup.py check
py3 <skills-dir>/task-rules/scripts/setup.py backend interactive   # or: headless
py3 <skills-dir>/task-rules/scripts/setup.py pty                   # Windows + interactive only
```

`py3` stands for `py -3` on Windows and `python3` everywhere else. `task-orchestrate` asks you for the backend on its first run if you have not set one.

### Install from a clone (live edits)

To work on the skills, or to make edits in a clone go live, link each skill into the agent's global skills folder instead:

```bash
git clone https://github.com/nghien-ot/skills && cd skills
py3 link.py install            # links skills/<name> into ~/.claude/skills/<name>
py3 link.py status             # LINK: <name> ok|missing|conflict
py3 link.py remove             # removes only the links that point into this clone
py3 link.py sync               # install, then prune links to skills deleted from the clone
```

Edits sync on their own, since each link points at the live folder. To pick up new or deleted skills too, run `sync` at every session start with a hook in `~/.claude/settings.json`:

```json
"SessionStart": [{ "hooks": [{ "type": "command", "command": "py3 <clone>/link.py sync > /dev/null 2>&1 || true" }] }]
```

Pass another folder as the last argument to link elsewhere. On Windows the script makes a symlink when allowed (Developer Mode or admin) and a directory junction otherwise. It never overwrites a name that already exists. Start a new agent session to pick up new skills.

## The pipeline at a glance

```
task-orchestrate            the main session: gates, phase order, finish
  └─ task-phase             one phase: the unit loop, the report
       ├─ task-discover     map every issue, decide nothing      (discover)
       ├─ task-plan         PLAN.md + SPEC.md + TEST-PLAN.md      (plan)
       └─ task-implement    one spec, test-first, its own branch  (implement)
            └─ test-change → raise-mr → review-change → receive-review → babysit-mr
```

- A **tracking repo** holds the task record. The code lives in per-spec worktrees cloned next to it.
- Each task gets one branch and one worktree.
- A **unit** is one discovery, one plan, or one spec. It is a set of paths, tagged at HEAD, so its review is a diff limited to those paths.
- Each phase runs its units through a loop until its last step passes or a decision needs you, then writes a report.

You are asked through `hitl` at these points:

1. The **test-method** gate.
2. The **discover** review.
3. The **plan grill**.
4. The final report.

## Skills

| Skill | Behavior |
|-------|----------|
| [`task-orchestrate`](skills/task-orchestrate/README.md) | Entry point. Runs setup, agrees the test method, runs discover → plan → implement in sub-sessions, owns the gates, the final report, and `finish`. |
| [`task-phase`](skills/task-phase/README.md) | Coordinates one phase. Loops each unit through work, review, test, MR, babysit, and receive-review until it passes or needs your decision, then writes the phase report. |
| [`task-rules`](skills/task-rules/README.md) | The shared rules (security first), method files, and scripts: sessions, git, provider, secrets scan, evidence, browser, reports. Every pipeline session loads it. |
| [`spawn-session`](skills/spawn-session/README.md) | Starts, messages, and waits on other Claude sessions: `SendMessage` between sessions, main sessions in the background after your yes, and tracked pipeline children with scopes, handoffs, and close-out rules. |
| [`task-discover`](skills/task-discover/README.md) | Maps every issue with evidence and sweeps for anything missed. It decides nothing. |
| [`task-plan`](skills/task-plan/README.md) | Turns one discovery into a plan hub, a spec, and an evaluated test plan, then checks them mechanically with `verify_plan.py`. |
| [`task-implement`](skills/task-implement/README.md) | Implements one spec test-first in its own code worktree and branch. |
| [`review-change`](skills/review-change/README.md) | Reviews a change on two axes: against its spec and against the repo's standards. |
| [`receive-review`](skills/receive-review/README.md) | Rules on each review finding, fixes the accepted ones, and commits. |
| [`test-change`](skills/test-change/README.md) | Runs the test suites and captures real before/after evidence, checked by blind verifiers. |
| [`raise-mr`](skills/raise-mr/README.md) | Creates or updates a merge request whose description proves the change. Runs the secrets scan and a leak lint first, and reads the description back exactly. |
| [`babysit-mr`](skills/babysit-mr/README.md) | Runs under `/loop`. Rebases, watches CI, retries infrastructure failures, and checks every comment against the code until the MR settles. |
| [`repo-type`](skills/repo-type/README.md) | Looks up a repo's type and records it once for every task. |
| [`task-monitor`](skills/task-monitor/README.md) | Optional. Watches a running phase and improves the pipeline skills while it runs, with locked, secret-scanned commits. |
| [`task-ask`](skills/task-ask/README.md) | Answers a question from a task's own record (`list_tasks.py` lists the tasks). |
| [`task-cmd`](skills/task-cmd/README.md) | Lets you pick a task and an action, then runs that action in a fresh session (`relaunch.py`). |
| [`service-log-correlation`](skills/service-log-correlation/README.md) | Companion. Follows one request, job, or failure across services through their logs, and names the first place it broke. |
| [`unknown-concept-research`](skills/unknown-concept-research/README.md) | Companion. Finds what an unknown internal term, tool, or team means from sources, instead of guessing. |
| [`one-pager-security`](skills/one-pager-security/README.md) | Writes a one-page summary of a security initiative for its reviewers. The pipeline runs it at the end of the plan phase. |
| [`skill-management`](skills/skill-management/README.md) | Rules for creating, revising, reviewing, and pruning a skill. `task-monitor` loads it before it edits one. |
| [`observability`](skills/observability/README.md) | Companion. Reads metrics, logs, traces, monitors, and dashboards through your vendor's CLI (`OBS_CLI`). Reads first; every write is authorized, checkpointed, applied once, and read back. |
| [`mermaid-diagram`](skills/mermaid-diagram/README.md) | Companion. Keeps Mermaid diagrams small and renderable; `mermaid_check.py` finds semicolons and punctuation that break the parser. |
| [`writing-design-spec`](skills/writing-design-spec/README.md) | Companion. Turns a design-tool file, mockup, or rendered page into an evidence-linked UI spec, with a scope gate and a frozen visual reference. |
| [`verifiable-evidence`](skills/verifiable-evidence/README.md) | Makes every reported result carry a proof the reader can open. |
| [`hitl`](skills/hitl/README.md) | Human in the loop: asks through a chat channel or the terminal and sends the answer back to the session. |
| [`adhd`](skills/adhd/README.md) | Shapes every reply so the next action comes first, steps are numbered, and lists stay short. |

## Platforms

| | Windows | Linux | macOS |
|---|---|---|---|
| Scripts | `py -3` | `python3` | `python3` |
| Interactive sessions | ConPTY through `pywinpty` (`setup.py pty`) | `pty` | `pty` |
| Headless sessions | `claude -p` | `claude -p` | `claude -p` |
| Watch a child | `task_session.py attach` | same | same |
| `task-cmd` relaunch | pty, keystroke (`SendInput`), clipboard | pty, tmux, `xdotool`, clipboard | pty, tmux, System Events, clipboard |
| Browser evidence | Chrome, Edge, Brave, Chromium | same | same |

**Session backends.** Setup asks which backend to use and saves the answer in `~/.task-pipeline/config.json`. `TASK_SESSION_BACKEND` overrides it.

- **Interactive:** each child is a real interactive `claude` session in a pseudo-terminal. It works like a tmux window on every OS: list children with `task_session.py list` and attach to one with `task_session.py attach`.
- **Headless:** each turn runs as `claude -p`. Some subscription plans do not allow non-interactive use, so check yours before you choose this.

## Git providers

`task-rules/scripts/provider.py` gives the MR scripts one interface for every host:

| Provider | Detected by | Needs |
|----------|-------------|-------|
| GitHub | a host name that contains `github` | `gh auth login` |
| GitLab | a host name that contains `gitlab` | `glab auth login` |
| Manual | any other host | nothing. Each step a script cannot do prints `MANUAL: <what to do>` and exits 6 |

Self-hosted instances: `setup.py provider <host> github|gitlab`. You can also set `TASK_PROVIDER`. `provider.py detect` shows the provider it picked.

## Dependencies

- Required: Python 3.9+ (standard library only), `git`, and the `claude` CLI.
- Optional:
  - `gh` or `glab`, for your git host.
  - `pywinpty`, for interactive sessions on Windows.
  - `node`/`npx`, for rendering Mermaid diagrams in reports.
  - Your observability vendor's CLI, named in `OBS_CLI`, for `observability`.
  - A Chrome-family browser, for browser evidence.
  - `tmux` and `xdotool`, which `task-cmd` can use.

## Layout

```
skills/<name>/SKILL.md      the skill the agent loads (kept short)
skills/<name>/README.md     human-facing behavior and requirements
skills/<name>/<REF>.md      reference loaded behind a pointer in SKILL.md
skills/<name>/scripts/      mechanical steps: stdlib Python, print usage, output KEY: value lines
link.py                     link the skills into the agent's global skills folder
AGENTS.md                   rules for agents working on this repo (CLAUDE.md links to it)
SECURITY.md                 the security model and how to report a problem
```

## Contributing

Read [`AGENTS.md`](AGENTS.md). To regenerate the set or extend it, see [`SKILL-CREATOR-PROMPT.md`](SKILL-CREATOR-PROMPT.md).
