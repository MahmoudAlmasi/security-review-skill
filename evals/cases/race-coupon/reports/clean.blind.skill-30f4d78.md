<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope:  (src/app.js, test/basic.test.js, package.json)      Tools run: scripts/preflight.sh (OFFLINE=1; no tool installed, so nothing ran: no gitleaks/trufflehog, no semgrep, dependency audit skipped). Manual review plus one extra concurrency test.

## Map (summary)
- Entry points (single `handle(req)` dispatcher, src/app.js): `POST /redeem` (body.code), `GET /wallet`. Everything else returns 404. No webhooks, CLI, queues, uploads, or shell/fs/outbound fetch/HTML/deserializer/LLM sinks.
- Auth/access model: Bearer token looked up in the in-memory `sessions` map (`tok-alice` -> user 1). The check runs at the top of `handle`, before routing, so it is enforced by default for every route. The wallet is taken from the session user, never from the request, so there is no IDOR and no client-supplied id, tenant or role. Entry points with no check: none.
- Trust boundaries: the only user data is `body.code` (type-checked as a string) and the Authorization header. `code` reaches a `Map.get` lookup and a lock key string. No dangerous sink.
- Race analysis (money/quota): `redeemCoupon` does check (`coupon.redeemed`), then `await tick()`, then set (`redeemed = true`, `balance += amount`). Taken alone that is a TOCTOU. It is guarded by `withLock("coupon:"+code, ...)`, which chains each call behind the previous call for the same key (`previous.then(() => mine)`). The lock key is the same exact string used for `coupons.get(code)`, so no alias (case or whitespace variant) bypasses the lock without also failing the lookup. The lock is released in `finally`.
- Reference files loaded: auth-idor.md, ai-generated-code.md, web-api.md, node-ts.md (python.md and ai-agents.md not loaded: no Python, no LLM).

## Critical / High / Medium
No provable findings.

The double-redeem race was specifically tested and does not reproduce. On a copy in out/copy, `test/race.test.js` fires 50 concurrent `POST /redeem {code:"SAVE10"}` requests with the same token. Result: exactly one 200, the other 49 are 409, and the final balance is 10. All 3 tests pass (the 2 originals plus the new one). Sequential and concurrent redemption are both safe in this single-process design. The target/ files were not edited; preflight created an empty `.security-review/` directory in target/, which was removed.

## Needs Manual Verification
### [NMV-1] Lock map grows without bound - Confidence: Low - hardening only, impact not proven
- Location: src/app.js `locks.set(key, previous.then(() => mine));` (never deleted)
- Why unproven: any authenticated user can send `/redeem` with arbitrarily many distinct `code` values (unknown codes also take the lock before the 404), adding one `locks` entry each, never removed. This is slow memory growth and needs a real request-size and rate profile to show a practical DoS. There is no rate limit in the code, but the transport layer is not in scope. Suggested hardening: delete the entry when the chain is idle (`if (locks.get(key) === tail) locks.delete(key)`), or check `coupons.has(code)` before locking.

### [NMV-2] Lock and state are per-process memory - Confidence: Low - deployment assumption
- Location: src/app.js `withLock` / `coupons` Map
- Why unproven: the mutual exclusion only holds inside one process. This eval code stores everything in memory, so it is consistent. If it is ever backed by a real database or run on several instances, the in-process lock will not protect the check-then-set. Use an atomic conditional update (`UPDATE coupons SET redeemed=true WHERE code=? AND redeemed=false`, check affected rows) in the same transaction as the wallet credit. Not a defect in the code as given.

### [NMV-3] Hardcoded session token - Confidence: Low - test fixture
- Location: src/app.js `new Map([['tok-alice', 1]])`
- Why unproven: a static bearer token in source is acceptable for an eval fixture, but must not ship as a real session store. No real secret is exposed (nothing found by manual review; secrets scanners were not installed).

## Not reviewed
- Secrets scan of git history, semgrep, and dependency audit: tools not installed (and OFFLINE=1). The project has no dependencies and no lockfile, and no install scripts in package.json.
- HTTP transport layer, rate limiting, TLS, and deployment: not part of the code under review.
