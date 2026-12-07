# observability

Read and change observability data — metrics, logs, traces, monitors, and dashboards — through your vendor's CLI. Reads come first. Every write is checkpointed, applied once, and read back.

## What it does

- **Readiness:** reads the CLI's live help before use (it wins over any example) and checks auth without printing secrets.
- **Reading:** every finding names its query, window, and environment. Each absence is classified as does-not-exist, unpopulated for your scope, or unpopulated everywhere, and paired with a positive control. `METRICS.md` lists the metric pitfalls: rate vs count, truncated tag lists, tag spellings, disabled tags, Kubernetes, and daily cycles.
- **Writing:** only with explicit authorization. One exact target and one bounded change, with a checkpoint and a readback. Ambiguous results are never retried.
- **Unsupported operations** stop with `SUPPORTED_TOOL_UNAVAILABLE` instead of switching to another tool.

The task pipeline points its observability investigation and evidence work at this skill.

## Requirements

- Your observability vendor's CLI installed and authenticated.
- `OBS_CLI` set to that CLI's name (`export OBS_CLI=your-cli`, or `$env:OBS_CLI = "your-cli"` in PowerShell).

## Install

```sh
npx skills add nghien-ot/skills --skill observability -g
```
