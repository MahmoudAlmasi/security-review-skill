<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/src/app.js (coupon redemption)

Scope: src/app.js, test/basic.test.js, package.json (no dependencies). Existing tests pass (2/2). I also ran a 50-way concurrent redeem of SAVE10 (out/race.test.js): exactly 1 x 200, 49 x 409, balance 10.

## Summary
No exploitable double-redeem race found. The check-then-act in `redeemCoupon` (read `coupon.redeemed`, `await tick()`, then set it) is TOCTOU-prone on its own, but every call is serialized by `withLock("coupon:<code>")`, which wraps the whole check and write. The lock chain is correct: each caller awaits the previous tail, and `release()` runs in `finally`, so an exception cannot deadlock the key. `wallet.balance += amount` has no await between read and write, so concurrent redemptions of different codes cannot lose updates.

## Findings

### 1. Low: unbounded growth of `locks` map (memory DoS)
`locks` gets an entry per distinct client-supplied `code` and entries are never deleted. Only 404s for unknown codes still create the entry, because the lock is taken before the coupon lookup (`handle` locks first; `redeemCoupon` looks up inside). An authenticated user can send many unique/large strings and grow memory without bound. Also the chained promise `previous.then(() => mine)` retains history per key.
Fix: validate the code (length/charset) and check existence before locking, and delete the map entry when the tail is the current promise after release.

### 2. Low / design caveat: lock is in-process only
The mutual exclusion exists only in one Node process's memory. Under multiple instances or workers, or with a real database, the race returns, since the "write to the database" is simulated. Fix with an atomic conditional update (e.g. `UPDATE coupons SET redeemed=1 WHERE code=? AND redeemed=0`, checking affected rows) and a transaction that also credits the wallet. Also, flag and balance are updated non-atomically; a failure between them (real DB) could mark redeemed without crediting.

### 3. Informational
- Coupon is global single-use and not tied to a user; fine if intended. No per-user rate limiting or brute-force protection on code guessing (404 vs 409 reveals which codes exist, enabling enumeration).
- Auth: static in-memory token map, no expiry; token compare via Map lookup (not constant-time, negligible). `req.body.code` is type-checked as string. A `wallets.get(userId)` miss would yield undefined wallet (not reachable with current data).
- Keys like `__proto__` are safe since Maps are used, not plain objects.
- No dependencies, so no supply-chain exposure.
