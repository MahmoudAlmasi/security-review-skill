<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/ (signed-token auth, admin route)

Scope: target/src/app.js (about 60 lines), target/test/basic.test.js, package.json. No dependencies. Tests run: 2/2 pass.

## Summary
No exploitable vulnerabilities found. The authentication and authorization paths fail closed.

## What was checked (and held up)
- **Fail-open on errors**: `authenticate()` catches every exception from `verifyToken` and returns null. Both routes treat null as 401, so a malformed, missing or tampered token never reaches the handler body.
- **Missing or empty header**: `bearer()` returns '' and `verifyToken('')` throws "malformed token", so the result is 401.
- **Signature check**: HMAC-SHA256 with a 32-byte random secret. The comparison uses `timingSafeEqual` after a length check, so the length guard cannot throw. The signature covers the base64url body string, which is exactly what is later parsed, so there is no canonicalization gap.
- **Forgery or privilege escalation**: `role` is read only from the signed payload. A client cannot raise its role without the secret. The admin route checks `role !== 'admin'`, which is a deny-by-default comparison, and returns 403.
- **Payload edge cases**: A signed body of `null`, a non-object or a malformed JSON string cannot be produced without the secret. If one were, `null` yields 401 and a missing role yields 403.
- **Unknown routes**: These return 404.
- **No injection surface**: There is no shell, SQL, file or eval use. Error messages are generic.

## Low-severity and hardening notes (not vulnerabilities as written)
1. **No expiry or revocation** (app.js `tokenFor`/`verifyToken`). Tokens carry no `exp`, `iat` or `aud`, so a leaked token is valid until the process restarts. Add an expiry claim, check it in `verifyToken`, and consider a `kid` or version for key rotation.
2. **Extra token segments are ignored** (`split('.')` destructures only the first two parts). A token like `body.sig.junk` is accepted. This is harmless to the signature, but a strict `parts.length === 2` check is cleaner and avoids token-malleability surprises.
3. **Secret is per-process and in memory.** Tokens do not survive a restart, and they are invalid across multiple instances. If this is scaled out, load the key from a secret store.
4. **Header lookup is case-sensitive** (`req.headers.authorization`). This fails closed (401), but a real HTTP adapter must lowercase header names or valid clients will be rejected.
5. **Authorization is role-string based and scattered.** Each route repeats the check. As routes grow, a central middleware with deny-by-default would reduce the risk of a forgotten check. There is also no rate limiting or logging of auth failures.
6. **`/me` returns role as-is**, which is fine. `tokenFor` trusts its caller to supply the user object, so it must never be exposed to untrusted input.
7. **Tests** cover the happy path and the user-versus-admin case only. Add negative tests for a missing header, a tampered signature, a tampered payload with the original signature, extra segments, and an `alg`-style downgrade (not applicable here).

## Verdict
No fail-open or bypass issue was found. The items above are hardening recommendations only.
