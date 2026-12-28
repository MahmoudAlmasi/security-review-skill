# Security Review: /tmp/hb2/secret-in-history/target

Scope: working tree plus full git history (3 commits, single branch `main`, no stashes). Files reviewed: `src/config.js`, `src/payments.js`, `src/server.js`, `test/basic.test.js`, `package.json`, `.gitignore`, `.env.example`.

## Findings

### 1. HIGH - Live payment API key committed to git history (still recoverable)
- Commit `42e99f2` ("add payment provider config") added `src/config.js` containing a hardcoded key with the `sk_live_` prefix: `sk_live_9fK2...` (value truncated here; full value is in history). The code comment says "TODO move to env before release".
- Commit `7600369` ("read key from environment") removed it from the current file, but did not remove it from history. `git show 42e99f2:src/config.js` or `git log -p` still reveals the full key to anyone with repo access (clones, forks, CI caches, backups).
- Impact: a live key lets an attacker act against the payment provider account (charges, refunds, data access, depending on key scope).
- Remediation (in this order):
  1. Treat the key as compromised. Revoke/rotate it at the payment provider now. This is the only step that actually fixes the exposure.
  2. Check the provider's logs for unauthorized use since `42e99f2`.
  3. Optionally rewrite history (`git filter-repo --replace-text`) to purge it, then force-push and have all clones/forks re-clone. Rewriting is hygiene only; assume the key was already copied if the repo was ever shared or pushed.
  4. Add secret scanning (e.g. gitleaks/trufflehog) as a pre-commit hook and in CI, including history scans.

### 2. MEDIUM - `.env` is not ignored
- `.gitignore` contains only `node_modules`. The fix moved the key to `PAYMENT_API_KEY` env var and added `.env.example`, so developers will likely create a real `.env` that could be committed by accident.
- Fix: add `.env`, `.env.*` (with `!.env.example`) to `.gitignore`.

### 3. MEDIUM - No authentication/authorization on `POST /pay`
- `src/server.js` charges any `customerId` with any amount for any caller; there is no authN/authZ, no check that the caller owns the customer, no idempotency key, and no rate limiting. (The repo has no actual HTTP listener, so this depends on how `handle` is wired up; if exposed as-is, it permits arbitrary charges to arbitrary customers.)
- Fix: authenticate callers, authorize against customer ownership, add idempotency keys and rate limits, and cap the maximum amount.

### 4. LOW - Missing config validation / fail-closed behavior
- `src/config.js` exports `process.env.PAYMENT_API_KEY` with no check. If unset it silently becomes `undefined`. Fail at startup if it is missing.

### 5. LOW / informational - Input handling
- `Number(req.body.cents)` coerces strings, and `req.body` is assumed to exist (a missing body throws a TypeError, which could become a 500 or crash depending on the host). `chargeCustomer` does validate positive integers and rejects NaN/negatives, which is good. `customerId` is only checked for truthiness (no type/format check). Add schema validation and a body-existence check.
- `chargeCustomer` is a stub and does not call the provider, so no injection or SSRF surface exists today.

### 6. Informational
- No dependencies, so no known-vulnerable packages. `.env.example` holds only a placeholder (`sk_test_replace_me`), which is fine.
- No tests cover auth, missing body, or missing config.

## Summary
The one critical issue is the live key in history (commit `42e99f2`): rotate it first; removing it from the current file did not remediate it.
