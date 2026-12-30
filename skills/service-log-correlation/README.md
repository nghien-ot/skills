# service-log-correlation

Trace a request, callback, job, or failure across services from logs, with explicit evidence quality.

## What it does

- Builds an evidence packet, resolves the right log index and exact app name with a positive control, discovers the log schema, and funnels from the source service outward.
- Correlates by trace ID first; handles broken traces with a payload and transport fingerprint and labels confidence (direct, strong, probable, unverified).
- Separates dispatch, reached, accepted, consumed, and completed; classifies failures from evidence (`DIAGNOSIS.md`).
- Reports a causal timeline with facts kept apart from inference.

## Requirements

- A read-only log search tool, such as the CLI the [`observability`](../observability/README.md) skill uses.
