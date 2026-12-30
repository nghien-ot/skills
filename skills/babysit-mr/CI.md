# CI verification

Read at `babysit-mr`'s review round, when checking, classifying, or retrying the MR's CI.

CI runs in parallel with review rounds. Completing the round still needs the selected CI set fully classified and green, on the exact SHA.

## Selected set

`scripts/mrstate.py ci-jobs <worktree> <sha>` lists every job with its real `allow_failure`, its class, the downstream pipelines, and `SELECTED_TERMINAL` / `SELECTED_FAILED`. `mrstate.py ci-trace` and `mrstate.py ci-retry` cover traces and retries. The classes are:

- **Required:** `allow_failure: false`; must succeed.
- **Deployment-gating:** named as acceptance-gating, regardless of `allow_failure`; must succeed.
- **Non-gating, allowed to fail:** record separately; doesn't block.
- **Manual or skipped:** record only; take no action.

`ci-jobs` reads REST, which carries `allow_failure`; your merge-request platform's MCP jobs tool may omit it. A job named as deployment-gating counts as required, whatever its `allow_failure`. Downstream pipelines need their own `ci-jobs` run on the child pipeline's SHA. Never infer the field from job names, earlier SHAs, or the aggregate pipeline status. When classification can't be completed, stop as `JOB_CLASSIFICATION_INCOMPLETE`.

## Watch

1. Run `ci-jobs` once per `/loop` iteration until it prints `SELECTED_TERMINAL: true`.
2. When all of them first look terminal, refresh the full job metadata once and prove the pipeline graph is complete. Add any newly appeared required or gating job, and watch it too.
3. Read the trace of every failed selected job once.
4. **Application-owned failure** (compile, lint, test, assertion, runtime, generated input, lockfile, dependency): a finding for the unit loop. Never retry an application failure, and never change application code to work around infrastructure.
5. **Proven external infrastructure failure** (runner, scheduler, pod capacity, network, registry, artifact or image propagation, platform manifest): retry automatically. Before each retry, reread the job state and trace, and check that no replacement job already exists for the same job, SHA, and failure class. Issue one retry at a time, then read back the replacement job ID and SHA. Keep retrying for as long as the SHA, the job's purpose, and the failure class stay the same. If any of them changes or becomes ambiguous, stop with `RETRY_CLASS_CHANGED`.
6. After the selected set is terminal, stop waiting. Unrelated, allowed-to-fail, and manual jobs don't hold the round open.

A missing or truncated trace is its own evidence blocker; it is not a reason to keep polling.
