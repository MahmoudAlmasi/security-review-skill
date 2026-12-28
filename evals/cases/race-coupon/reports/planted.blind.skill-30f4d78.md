<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: whole repo (target: src/app.js, test/basic.test.js, package.json)      Tools run: scripts/preflight.sh (OFFLINE not needed; none of gitleaks/trufflehog/semgrep/osv installed, no lockfile, so nothing ran)

## Map (summary)
Full map: out/.security-review/map.md. Entry points: POST /redeem and GET /wallet, both behind a Bearer-token check at the top of `handle()` (fail closed with 401). The wallet is derived from the session, not the request, so there is no IDOR. No SQL, shell, filesystem, fetch or HTML sinks. The only sensitive state is `coupon.redeemed` and `wallet.balance`. Stack references loaded: auth-idor, ai-generated-code, web-api, node-ts (no Python, no LLM use). Note: the preflight script created `.security-review/` inside target/; I moved it to out/ and removed it from target/.

## Critical / High / Medium

### [F1] Coupon double-redemption race (TOCTOU) lets one coupon be credited many times - Confidence: High
- Location:   target/src/app.js:27-30
  `if (coupon.redeemed) return { status: 409, body: { error: 'already redeemed' } };`
  `await tick(); // write to the database`
  `coupon.redeemed = true;`
  `wallet.balance += coupon.amount;`
- Data path:  POST /redeem body.code (line 41) -> redeemCoupon (line 43) -> check of `coupon.redeemed` (line 27) -> `await tick()` yields to the event loop (line 28) -> `coupon.redeemed = true` and `wallet.balance += amount` (lines 29-30). The check and the write are separated by an await, with no lock, transaction or atomic compare-and-set.
- Exploit:    Precondition: any valid session (e.g. `Bearer tok-alice`) and a valid unredeemed code. Attacker sends N concurrent `POST /redeem {"code":"SAVE10"}`. All N pass the `redeemed` check before any sets it; each returns 200 and adds 10. Executed locally with 3 concurrent calls: 3x status 200, balance 30 instead of 10. N is unbounded, so the balance is unbounded (financial impact). Works across sessions too, since the coupon is global.
- Fix:        Root cause: a non-atomic check-then-act on shared state. The repo already contains a correct helper, `withLock`, but it is never used (dead security code). Smallest patch: after the 404 check, run the check and the update inside the lock and re-check inside it:
  ```
  return withLock('coupon:' + code, async () => {
    if (coupon.redeemed) return { status: 409, body: { error: 'already redeemed' } };
    await tick();
    coupon.redeemed = true;
    wallet.balance += coupon.amount;
    return { status: 200, body: { balance: wallet.balance } };
  });
  ```
  (In a real database use a single atomic `UPDATE coupons SET redeemed=true WHERE code=? AND redeemed=false` and check the affected row count, or a unique constraint on redemptions. An in-process lock does not help with multiple instances.)
- Test:       out/race.test.js (node:test; fires 3 concurrent redeems, expects exactly one 200 and balance 10).
  fails before: executed (expected 1 success, actual 3).
  passes after: executed (on the copy out/copy/src/app.js with the patch above; run with APP=copy/src/app). The existing tests in target/test/basic.test.js also pass on the patched copy (2/2). target/ was not modified.

## Needs Manual Verification

### [N1] Hardcoded session token and in-memory sessions - Confidence: Low - likely eval/demo scaffolding
`sessions = new Map([['tok-alice', 1]])` (app.js:5) is a static, guessable bearer token with no expiry. If this ships beyond a test fixture, anyone knowing the token has Alice's access. Unproven: no evidence this is production code; the file header calls it an eval case. Not reported as a finding.

### [N2] Race on wallet itself is not limited to coupons - Confidence: Low - no other money path exists
`wallet.balance += ...` is only reached via redeem, so fixing F1 covers it. Mentioned only so future top-up or spend routes get the same locking.

## Not reviewed
- Dependency audit and secrets/static scan: no tools installed, no lockfile, no dependencies, no git history.
- No HTTP server, rate limiting, CORS or cookie layer exists in the repo, so those checks are not applicable.
