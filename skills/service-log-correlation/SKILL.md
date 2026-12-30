---
name: service-log-correlation
description: Use when tracing a request, callback, job, or failure across services through logs, because one service's logs rarely show the whole path end to end.
---

# service-log-correlation

Trace one request, callback, job, or workflow across internal services. Discover the log tool, index, and field names; assume none of them.

Logs are internal data. Use a read-only log tool; the `observability` skill covers one when it is set up. When no log tool is available, report that and stop, because guessed index names and ad hoc API calls produce confident wrong answers. Keep credentials, tokens, headers, cookies, and unredacted bodies out of every reply. Diagnosing never mutates, retries, cancels, or replays the operation.

## Steps

1. **Evidence packet.** Record the smallest set of anchors: environment and timezone; source and expected downstream services; a timestamp or bounded range; operation, method, route, or workflow stage; any trace, span, request, correlation, or invocation ID; business-safe IDs (record, workflow, task, order, a unique smoke tag); expected payload keys; the observed client status and whether the call is sync or async. Normalise times to UTC. Start narrow: about ±5 seconds for a sync call, ±1–5 minutes for async; widen only for evidence of queueing, retries, clock skew, or ingestion delay. Done when the anchors are written down.

2. **Resolve the index and app name.** A service ships to one index, and neither its name nor a sibling's index predicts it. Probe candidate indices, confirm the exact application name the index uses (often not the common name), and record both in the packet. Probe the primary cluster first; when it returns nothing, probe the other clusters the log tool lists for that environment. Always pass an explicit start and end time. Treat an empty result as unresolved until a positive control (the last hour, same app name) returns lines on some cluster; empty everywhere means a wrong app name, not a silent service. For events older than the tool's retention window, ask the user where archived logs live. Done when the index and exact app name are confirmed by a positive control.

3. **Discover the schema.** Query with the app name and one strong identifier, projecting only useful fields. Inspect time, ownership (`app_name`, `service`, `logger`), tracing (`trace_id`, `span_id`), request correlation (`request_id`, `correlation_id`), HTTP (`method`, `path`, `status`, `latency`), outcome (`level`, `message`, `error`), and client or destination clues. Field spellings vary: when a projected field comes back empty, read the returned message and retry with the spelling present. Done when you know which field names this service uses for each anchor.

4. **Funnel outward from the source.**
   1. Find the source service's business event by the unique tag or record ID.
   2. Recover its exact timestamp and correlation fields.
   3. Collect its local sequence by exact trace ID.
   4. Identify the outbound boundary: destination, method, route, status, latency, error, body size.
   5. Search the downstream service and any gateway or proxy in the same narrow interval.
   6. Follow the downstream trace through handlers, storage, queues, and workers to a terminal state.

   Done when the chain reaches a terminal state or the boundary where it stops.

5. **Correlate by trace ID first.** An exact trace ID is the strongest cross-service key. Sort events chronologically, separate source app, HTTP-client, gateway, downstream access, and handler logs, and verify causal order rather than proximity. A log line may lack the trace field while adjacent lines carry it; correlate such a line by app or pod, timestamp, destination, method, status, and surrounding sequence, and say it lacks direct linkage. When the trace changes or ends at a boundary, or a field is absent, or the failure needs classifying, follow [`DIAGNOSIS.md`](DIAGNOSIS.md). Done when each hop is linked by trace ID or labelled with its confidence.

6. **Report a causal timeline.**

   | UTC time | Component | Correlation | Evidence | Interpretation |
   |----------|-----------|-------------|----------|----------------|

   Then state the confirmed chain, the exact failure boundary, the strongest fields and timestamps, the correlation confidence, the verified impact on authoritative state, the missing or sanitized evidence, and the narrowest corrective action or next read-only check. Keep facts apart from inference ("router-level 404 is strongly supported" rather than naming a path the logs hide). Done when every row cites a retrieved log line and every inference is labelled.
