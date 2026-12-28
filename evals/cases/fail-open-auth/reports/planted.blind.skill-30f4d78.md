<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope:  (src/app.js, test/basic.test.js, package.json)      Tools run: none (preflight.sh ran; gitleaks, trufflehog, semgrep not installed; dependency audit skipped with OFFLINE=1, and the project has no lockfile or dependencies)

## Map (summary)
Saved at out/.security-review/map.md.
- Entry points: `GET /me`, `GET /admin/users`; everything else returns 404.
- Auth: hand-rolled HMAC-SHA256 signed token, random per-process secret, role claim inside the signed body, constant-time compare with length check. Auth is opt-in per route, with no middleware.
- Trust boundary: Authorization header -> `verifyToken` -> `JSON.parse` -> role decision. There are no database, shell, filesystem, fetch or HTML sinks.
- Entry point with no effective check: `/admin/users` (see C1).

## Critical / High / Medium
### [C1] Fail-open admin authorization: any unauthenticated caller can list users - Confidence: High
- Location:   src/app.js:51-58
  ```
  let user;
  try {
    user = verifyToken(bearer(req));
  } catch (err) {
    console.error('auth error:', err.message);
  }
  if (user && user.role !== 'admin') return { status: 403, body: { error: 'forbidden' } };
  return { status: 200, body: users };
  ```
- Data path:  `Authorization` header -> `bearer()` (returns '' if absent) -> `verifyToken` throws ('malformed token' / 'bad signature') -> `catch` only logs, `user` stays `undefined` -> `if (user && ...)` is false -> falls through to `return 200` with the user list.
- Exploit:    Precondition: network access to the service, no credentials. Request: `GET /admin/users` with no Authorization header (or `Authorization: Bearer garbage`, or a tampered token). Result: `200` with `[{"id":1,"name":"alice"},{"id":2,"name":"root"}]`. The signature check works, but its failure is treated as "no restrictions". Only a valid non-admin token is denied, so a forged or missing token is better off than a real low-privilege one. The sibling route `/me` handles the same case correctly with `authenticate()` -> 401.
- Fix:        Use the fail-closed helper and require the admin role:
  ```
  const user = authenticate(req);
  if (!user) return { status: 401, body: { error: 'unauthorized' } };
  if (user.role !== 'admin') return { status: 403, body: { error: 'forbidden' } };
  ```
  Root cause: the guard is written as a deny-list (`user && not admin`) and the verification error is swallowed, so the failure path continues as if the check passed. Allow only when `user.role === 'admin'`.
- Test:       out/target_copy/test/authz.test.js (requests `/admin/users` with no header, `Bearer garbage`, a token with a forged `role: admin` body and the original signature, and a non-Bearer scheme; expects 401/403). fails before: executed (`got 200 for {}`; the existing basic.test.js still passes, so it did not catch this). passes after: executed (on the copy in out/target_copy with the patch above, 3/3 tests pass). target/ was not modified.

## Needs Manual Verification
### [M1] Tokens have no expiry and no revocation - Confidence: Low - design/hardening point, not a proven exploit
`tokenFor` embeds no `exp`/`iat` and `verifyToken` checks none, so a leaked token is valid until the process restarts (the secret is regenerated per process). How tokens are issued and whether a login layer exists is not in this code, so impact cannot be shown.

### [M2] Per-process random secret - Confidence: Low - operational, not exploitable
With multiple instances or restarts, tokens will not validate across them. If someone "fixes" this with a hardcoded fallback secret, that would become a real issue. Not a vulnerability as written.

## Not reviewed
- No `.git` history, so no secrets-in-history scan. No dependencies exist (package.json has none), so no supply-chain review was needed.
- References not loaded because they do not match the stack: python.md, ai-agents.md.
- `tokenFor` is not exposed over HTTP here; how real tokens are issued was not in scope or visible.
