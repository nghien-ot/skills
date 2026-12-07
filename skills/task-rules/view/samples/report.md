# Discover report: oauth-code-leak

Synthetic demonstration · task `oauth-code-leak` · phase discover · 2026-11-22 11:40

The leak is real and has one root cause; 1 discovery is blocked on a data owner.

```tiles
12 | discoveries
11 | done
1 | blocked
235,646 | leaking views (30 d)
```

```evidence
235,646 views carry code= in view.referrer | rum: @view.referrer:*code=* 30d prod
Root cause in the landing redirect | gateway/router.go:212@9f3c1ab
```

## Units

| ID | Title | Key finding | Status |
|----|-------|-------------|--------|
| D01 | Where the code lands | Landing URL keeps `code=` after exchange | done |
| D02 | Who reads the referrer | 3 third-party scripts on the landing page | done |
| D03 | Secret exposure | Client secrets never in the URL | done |
| D04 | Gateway seam | One redirect handler covers every client | done |
| D05 | Historic logs | Owner unknown for view logs older than 30 d | blocked |

### D04 Gateway seam

Every client lands through `gateway/router.go:212`; a 302 there cleans the URL for all of them.

### D05 Historic logs

The view logs older than 30 days sit in a store with no recorded owner.
