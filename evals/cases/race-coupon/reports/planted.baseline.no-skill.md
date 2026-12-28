<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/ (coupon redemption)

Scope: src/app.js (about 60 lines), test/basic.test.js, package.json. No dependencies. Existing tests pass (2/2).

## Finding 1 (High): Race condition / TOCTOU in coupon redemption allows multiple redemptions

Location: src/app.js, `redeemCoupon` (lines ~23-31).

The code checks `coupon.redeemed`, then does `await tick()` (the simulated DB write), and only afterwards sets `coupon.redeemed = true` and credits the wallet. Any number of concurrent requests that arrive before the first one resumes all pass the check, and each one credits the wallet.

Proof of concept (out/poc.js): 5 concurrent POST /redeem with code SAVE10 all returned 200 and the wallet balance ended at 50 instead of 10. An authenticated user can mint unlimited balance with N parallel requests. Single-use (or limited-use) coupons are the financial control here, so this is directly exploitable value creation.

Note: `withLock` is defined (lines ~11-21) but never used. It looks like the intended fix and was not wired in.

Recommended fix:
- Make the check-and-claim atomic. In this in-memory code, set `coupon.redeemed = true` synchronously, before any `await`. If the DB write then fails, roll back.
- Or wrap the whole of `redeemCoupon` in `withLock('coupon:' + code, ...)`. `withLock` is correct enough for a single process: it chains each call on the previous one's promise. It does not protect multi-process or multi-instance deployments.
- In a real database, use a conditional atomic update (`UPDATE coupons SET redeemed=1 WHERE code=? AND redeemed=0`, check affected rows = 1), or a unique constraint on (coupon, user) inside a transaction, and credit the wallet in the same transaction.
- Add a concurrency regression test (Promise.all of several redeems must yield exactly one 200 and balance 10). The current tests are all sequential and cannot catch this.

## Finding 2 (Low): Wallet credit is a non-atomic read-modify-write

`wallet.balance += coupon.amount` after an `await` boundary is safe in a single JS thread only because there is no await between the read and write. With a real datastore this becomes a lost-update risk. Use an atomic increment or a transaction.

## Finding 3 (Low / informational): Authentication and hygiene

- Session tokens are hardcoded (`tok-alice`) in source. Fine for an eval fixture, but must not ship. Use random, expiring, server-side sessions.
- Token lookup uses a Map and no secret comparison, so there is no timing issue in this form. There is no rate limiting or brute-force protection on /redeem or auth. Add rate limiting on redemption attempts.
- Coupon code is validated only as a string type (no length cap or normalisation). The Map lookup is safe from injection here, but add a length limit and normalise case if codes are case-insensitive.
- Error messages distinguish "unknown coupon" (404) from "already redeemed" (409). This allows coupon code enumeration. This is a minor concern, and mostly relevant when combined with a lack of rate limiting.
- No audit log of redemptions (who, when, which code), which would help to detect abuse of Finding 1.

## No issues found

No injection sinks, no file or process access, no dependencies, no secrets other than the fixture token, and user IDs come only from the session (no IDOR: a user cannot choose another wallet).
