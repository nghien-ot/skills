# Diagnosis

Read when a trace breaks, a field is missing, or a failure needs classifying. The goal is a conclusion stated at the strength the evidence supports.

## Trace discontinuity

An upstream, gateway, async boundary, or misconfigured client can drop the incoming trace ID and start a new one. Correlate by a payload and transport fingerprint, using as many independent matches as exist:

1. exact timestamp within a plausible latency window;
2. source and destination services;
3. method and an established route;
4. unique non-sensitive payload values (workflow, task, record, ticket ID, smoke tag, idempotency key, event ID);
5. payload shape (action name, step number, event or callback type, key set);
6. request or response body size, when bodies are sanitized;
7. status code and distinctive error text;
8. user agent, client library, addresses, pod, or region;
9. a downstream-created trace or request ID appearing right after the matching inbound request.

Prefer stable unique identifiers over generic values, and quote the minimum sanitized fields. Label confidence:

| Confidence | Meaning |
|------------|---------|
| Direct | the same trace or request ID crosses the boundary |
| Strong | a unique payload identifier plus matching time, route, and transport |
| Probable | matching time, endpoints, method and status, and payload shape, with no unique identifier |
| Unverified | only temporal proximity or a generic error |

## Dispatch, acceptance, completion

Report each stage separately: **dispatched** (the source selected the action and called its client), **reached** (a response arrived, or the downstream access log shows the request), **accepted** (the documented success status or handler acceptance), **consumed** (the handler or workflow processed it), **completed** (authoritative state shows the intended result). A source record reaching a terminal state does not prove delivery, and a `2xx` proves acceptance only.

## Failure classes

| Class | Evidence |
|-------|----------|
| Transport failure | DNS, refused connection, TLS, timeout, or a transport error with no `resp_status`; the downstream may log nothing |
| Gateway or proxy rejection | gateway app log with route or cluster metadata, and no downstream access log; a generic gateway `404` can mean a missing host or path mapping |
| Application router `404` | downstream access log returns `404` fast, with no handler or lookup logs; supports an unmatched method or path, and the exact path must be visible or verified from config or source before it is named |
| Business-resource `404` | a known handler logs a lookup for a workflow, task, or entity, then returns not found |
| Application rejection | the handler logs a validation, state, sequencing, authorization, or payload error and returns non-success |
| Partial success | the source persisted state before the callback failed, or the downstream accepted before later processing failed; name the last authoritative successful stage and whether a safe, idempotent retry exists, and recommend no blind replay |

## Sanitized and missing evidence

Logs may replace paths, bodies, or headers with `[not shown]`, `<ignored>`, or `<redacted>`. Use body size, method, status, client, timestamp, and adjacent structured lines; recover route contracts from source or deployment config; search by safe identifiers present in app-level logs; and state exactly which detail stays unavailable.

"No logs found" stays unresolved until you have checked UTC conversion and ingestion delay, the exact app name against destination or client labels, singular and plural field names, whether the trace changed at the boundary, whether the projection omitted the data, and whether the log server was disconnected or the query failed. A tool transport error is not a negative result: retry a small bounded number of times, then report the blocker without changing server configuration.

## A missing field needs its own positive control

Loggers drop correlation context per call site, not per request. Before reading anything into a missing `trace_id` or `request_id`:

1. Sample neighbouring lines from the same call site or logger class, same window and instance. If they also lack the field, the absence is a logging artifact.
2. Sample unrelated lines from the same instance and window. If many carry the field, the instance is not globally untraced, which narrows the artifact to specific call sites.
3. Look for the same log statement emitted elsewhere with the field populated. One statement appearing both traced and untraced is strong evidence about invocation context.

"This event was not part of a traced request" needs step 3 or equivalent. Without it, the finding is "this call site does not emit trace context", a tooling gap and not a diagnostic signal.
