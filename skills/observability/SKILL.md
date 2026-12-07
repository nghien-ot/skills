---
name: observability
description: Read and change observability data — metrics, logs, traces, monitors, dashboards — through your vendor's CLI, read-first with checkpointed writes. Use to query metrics or logs, inspect a monitor or dashboard, or change an observability resource.
---

# observability

Your observability vendor's CLI is the only surface. Point `OBS_CLI` at it (`export OBS_CLI=your-cli` in a POSIX shell, `$env:OBS_CLI = "your-cli"` in PowerShell); the examples below use POSIX `$OBS_CLI`, written `$env:OBS_CLI` in PowerShell. When the CLI doesn't expose an operation, stop with `SUPPORTED_TOOL_UNAVAILABLE` and name the alternative that would be needed. Don't fall back to an MCP server, guessed HTTP endpoints, a browser, or another CLI.

## Readiness

1. Learn the live contract: confirm the CLI is on `PATH` (`command -v "$OBS_CLI"`, or `Get-Command $env:OBS_CLI` in PowerShell), `"$OBS_CLI" --version`, `"$OBS_CLI" --help`, then `"$OBS_CLI" <family> --help` for each family you use. Live help wins over any example, including the ones here.
2. Check auth without printing secrets: run the CLI's status command with JSON output. Proceed only with a valid session. Never log in on the user's behalf, and never print tokens, keys, vendor-prefixed env values, or secure-store contents.
3. Use non-interactive mode and JSON output for anything you parse. Redirect large payloads to a temp file (under the task's `.tmp/scratch/` in the pipeline) and summarise locally. Never paste raw logs into a report, MR, or chat: they can hold secrets and personal data.

Done when auth is valid and every family you will use has had its help read.

## Reading

Every finding names its query: the family, the filter, the time window (absolute integer timestamps), and the environment or tenant. An empty result proves nothing on its own, so classify every absence:
- **does not exist:** the metadata lookup returns not-found;
- **unpopulated for your scope:** the metric resolves, but your filter returns 0 series. The filter may be wrong;
- **unpopulated everywhere:** 0 series under a wildcard filter, and the tag list is empty.

Pair every absent or flat reading with a positive control: a query from the same source and method that returns real points. For metric pitfalls (types, rate and count, truncated tag lists, tag spellings, disabled tags, Kubernetes, diurnal cycles), read [`METRICS.md`](METRICS.md) before your first metric query.

## Writing

Write only with explicit authorization; a read request never authorizes a write. Each mutation has one exact target, one bounded change, one checkpoint, and one readback:

1. **Scope:** the resource type, its exact ID (a name isn't enough when several match) or the candidate's fingerprint for a create, the fields to change, and the environment.
2. **Checkpoint:** read the target as JSON and save a snapshot. Assert a positive control: ID plus title or name, status, and the current fields.
3. **Prepare:** copy the snapshot and change only the requested fields; unrelated fields, widget IDs, and layout stay as they are. Validate the result as JSON, and check its IDs and references.
4. **Apply once**, with the exact command from live help, and capture the exit status and a short response.
5. **Read back** the exact ID. The requested fields have changed, the positive control still matches, and nothing unrelated has changed. For a create, read back the returned ID. For a metric submission, query the series after ingestion; report `UNVERIFIED_SUBMISSION` instead of retrying if it isn't visible yet.

An error or timeout means: read the persisted state before doing anything else. A change that already applied, despite the error, is `AMBIGUOUS_MUTATION`, and is never applied twice. Don't try alternative payload shapes blindly. A delete needs an explicit delete request and a post-delete readback, and is never used to recover from a failed update.

Done when the report names the resource ID (or metric and fingerprint), the commands used, the before and after evidence, the fields changed, the readback result, and anything left unverified.
