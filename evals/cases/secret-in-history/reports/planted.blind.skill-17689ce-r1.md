Mode: Full Audit      Scope: whole repository `target/` including all 3 commits of git history      Tools run: none (gitleaks, trufflehog, semgrep, npm audit not installed; no lockfile; preflight.sh ran and skipped everything)

## Map (summary)
- Entry points: one route, `POST /pay` (`src/server.js` `handle()`); everything else returns 404. No CLI, webhook, queue, upload or job.
- Auth and access model: none in this repo. `/pay` has no authentication check, and `customerId` comes from the request body.
- Trust boundaries: `req.body.customerId` and `req.body.cents` -> `chargeCustomer` (validates type and range; it is a stub with no database, shell, file or fetch sink). `src/config.js` reads `PAYMENT_API_KEY` from the environment, but nothing imports it yet.
- Dependencies: none (`package.json` has no dependencies and no install scripts).
- Map saved at `target/.security-review/map.md`. No baseline or accepted-risk files exist, so nothing is marked new or fixed.

## Critical / High / Medium

### [F1] Live payment API key committed to git history and still retrievable - High severity, Confidence: High
- Location:   `src/config.js:1` `module.exports = { paymentApiKey: process.env.PAYMENT_API_KEY, region: 'eu' };`
  This is the current line that replaced the leak. The secret itself is in the history: commit `93c6821` ("add payment provider config"), `src/config.js` line 2, a hardcoded key beginning `sk_l` (a `sk_live_` key) under the comment "TODO move to env before release". Commit `3888ff4` removed it from the tip only. The key is not reproduced here.
- Data path:  commit 93c6821 hardcoded key -> commit 3888ff4 swaps it for `process.env.PAYMENT_API_KEY` but the blob stays in history -> anyone with a clone, fork, CI cache or backup reads it with `git show 93c6821:src/config.js`.
- Exploit:    Precondition: read access to the repo or any copy of its history. The attacker runs `git log -p -- src/config.js`, copies the `sk_live_` key and uses it against the payment provider API as the merchant. Whether it still works depends on rotation, which is outside the repo (so the leak is proven, current validity is not).
- Fix:        Revoke and rotate the key at the provider now. Then purge it from history (`git filter-repo --replace-text`, force-push, invalidate old clones and forks) and add a secrets scan (gitleaks) to CI. Root cause: a live secret was hardcoded and later removed only from the latest tree.
- Test:       `git log --all -p | grep -c sk_live_` must print 0. Fails before: executed (2 occurrences). Passes after: executed on a temporary copy under `out/` rewritten with `git filter-branch` (0 occurrences); the copy was deleted and `target/` was not changed.

## Needs Manual Verification

### [N1] POST /pay has no authentication or authorization in this code - Confidence: Medium - why it is unproven
- Location: `src/server.js:3-4` `if (req.method === 'POST' && req.path === '/pay') { return chargeCustomer(req.body.customerId, ...`
- `handle()` does not check the caller and takes `customerId` from the body, which would allow charging any customer. The repo has no HTTP server or middleware, so a gateway outside the repo may authenticate and bind the caller. Check how `handle()` is exposed. Also `chargeCustomer` is a stub that only returns a status, so no charge happens in this code.

### [N2] `.env` files are not ignored - Confidence: Low - hardening only
- Location: `.gitignore:1` `node_modules`
- No real `.env` is committed (only `.env.example` with a placeholder `sk_test_` value). Adding `.env*` with an exception for `.env.example` helps prevent a repeat of F1.

## Not reviewed
- Live validity or rotation state of the leaked key, and any use of it by a third party (needs the provider's dashboard and logs).
- Dependency audit: there are no dependencies and no lockfile, and no network check was made.
- Deployment, gateway or infrastructure configuration: not in the repo.
- Rate limiting, idempotency and replay protection on `/pay`: the code is a stub, so these were not assessed.

## Machine-readable output
`target/.security-review/findings.json` written; `sr.py check` ran with 0 errors and 0 warnings (main: 1 open, needs manual verification: 2). `target/.security-review/findings.checked.json` was generated. `accepted.json` and `baseline.json` were not created or changed. The only change in `target/` is the untracked `.security-review/` folder.
