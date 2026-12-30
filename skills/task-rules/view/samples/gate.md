# Plan gate: P03 decides where the OAuth `code` is stripped

Task `oauth-code-leak` · branch `oauth-code-leak` · 2026-11-22 14:05 · synthetic demonstration data

5 plans cover 11 of 12 discoveries; **1 blocking decision** before implement.

```tiles
5 | plans
11/12 | discoveries covered
1 | blocking
3 | advisory
2 | high risks
```

```rail
P01 | done | Strip `code=` at the gateway
P02 | done | Rotate leaked client secrets
P03 | blocked | Redirect handling in web app | 2/3
P04 | done | Referrer-Policy header
P05 | pending | Purge historic view logs
```

## P03: where is the `code` stripped from the landing URL?

```options P03
a: Gateway 302 to a clean URL
  One place, covers every client. Adds one redirect hop.
  cost: +1 hop, ~40 ms p50
  recommended: one seam, no client release
b: Web app `history.replaceState` on load
  No extra hop, but the code is already in the referrer of the first subresource requests.
  cost: leak window before the script runs
c: Both
  Belt and braces; two seams to keep in sync across gateway and web app.
  cost: double maintenance
```

```gate
Approve plan gate
reply: approve
requires: P03
Irreversible: starts implement for P01–P05. Unlocks once P03 is called.
command: /task-orchestrate /Users/you/works/tasks/oauth-code-leak approve
```

```evidence
Leak confirmed in production traffic | 12,345 views carry `code=` in `view.referrer` (30 d, prod)
Discovery behind P03 | `discover/D04.md#evidence`
Gateway seam for option a | `gateway/router.go:212@9f3c1ab`
Uncovered discovery | 1 of 12 waits on the P05 data owner
```

## Units

| ID | Title | Key finding | Risk | Status |
|----|-------|-------------|------|--------|
| P01 | Strip `code=` at the gateway | 1 route handler, 4 call sites | medium | done |
| P02 | Rotate leaked client secrets | 3 clients, 0 downtime with dual keys | low | done |
| P03 | Redirect handling in web app | 2 viable seams, decision open | high | blocked |
| P04 | Referrer-Policy header | `strict-origin` on 7 of 7 entry pages | low | done |
| P05 | Purge historic view logs | 12,345 rows, owner unconfirmed | high | pending |

### P03 - Redirect handling in web app

| Fact | Evidence |
|------|----------|
| The landing URL carries `code=` for 1 render before redirect | `web/src/auth/callback.ts:41@9f3c1ab` |
| First subresource requests send it as referrer | HAR capture, `evidence/P03-before.har` |

### P05 - Purge historic view logs

| Fact | Evidence |
|------|----------|
| 12,345 rows hold `code=` in `view.referrer` | query in `discover/D04.md#query` |
