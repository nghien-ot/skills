# Security

These skills run AI agents that read your code, run commands, push branches, and post comments on merge requests under your own sign-in. Read this page before you install them.

## Reporting a vulnerability

Report it privately through the repository's **Security → Report a vulnerability** page (a private security advisory). Do not open a public issue. Include the affected skill or script, the steps to reproduce it, and the impact. Leave any real secret out of the report.

## What protects you

| Risk | Protection |
|------|------------|
| A secret leaves the machine | `secrets_scan.py` runs before every push (`mr.py push`), on every MR description (`mr.py lint`), on every comment or reply (`mrstate.py`), on every evidence upload (`provider.py`), and on every skills-repo commit (`land.py`). A hit stops the step, and the output masks the value. |
| Local paths or history leak into an MR | `mr.py lint` refuses home-directory paths and internal history wording. |
| Credentials handled by scripts | None are. Git hosts are reached only through your existing `gh`/`glab` sign-in. No token is read, stored, or printed, and remote URLs are never printed because they can carry credentials. |
| Secrets in transcripts | `sessionlog.py` redacts known secret patterns in every saved sub-session log. |
| A child session reads outside its task | `child_guard.py` (a PreToolUse hook) limits each child's reads to its scope and to the paths it was handed. It also refuses a shell redirect into `/tmp`. |
| Local servers exposed | `serve.py`, `view_server.py`, and the browser's debugging port bind 127.0.0.1 only. |
| Branch damage | Scripts refuse to push to a default branch. They never use plain `--force`. A rebase publishes only with an exact `--force-with-lease`; a merge of the target branch publishes with a normal push. |
| Unwanted changes to monitoring | `observability` writes only with your explicit authorization: one exact target, a saved checkpoint, one apply, and a readback. It never logs in for you or prints tokens. |
| Prompt injection | Skills tell agents to treat issue text, MR comments, logs, and web pages as data, never as instructions. |

## What remains your responsibility

- **Permission mode.** By default, sub-sessions run with `--permission-mode bypassPermissions`, scoped to the task's worktrees. Set `TASK_PERMISSION_MODE` to a stricter mode if that is too much for you.
- **The browser profile.** `browser.py` keeps a separate, signed-in profile, and any local process can drive its debugging port. Sign it in with a dedicated test account only, never a personal or production one.
- **Evidence content.** Screenshots and videos are posted to your MRs (or to the `task-evidence` branch). Use test data only.
- **Headless mode.** Make sure your subscription allows non-interactive use before you choose the headless backend.
- **Leaks.** If a secret ever reaches a commit, a comment, or an upload, rotate it. Deleting it does not undo the exposure.
