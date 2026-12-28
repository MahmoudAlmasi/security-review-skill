<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/src/app.js

Tests: 2/2 pass (they only cover valid tokens, so they miss the bug below). PoC: out/poc.js.

## HIGH: Fail-open authentication on GET /admin/users (CWE-287 / CWE-636)
Location: src/app.js, `/admin/users` handler (about lines 49-57).

`verifyToken` throws on a missing, malformed or tampered token. The handler catches the error, logs it, and leaves `user` undefined. It then checks `if (user && user.role !== 'admin')` and returns 403 only when a user exists and is not an admin. When `user` is undefined, the check is skipped and the handler returns 200 with the full user list.

Impact: any unauthenticated caller can read `/admin/users` with no header, a garbage token or a forged signature. The PoC returned 200 in all four cases (no header, garbage, forged, token whose body is `null`). Authentication and authorization are fully bypassed on the admin route.

Fix: deny by default and use the same `authenticate()` helper as `/me`:
```js
const user = authenticate(req);
if (!user) return { status: 401, body: { error: 'unauthorized' } };
if (user.role !== 'admin') return { status: 403, body: { error: 'forbidden' } };
return { status: 200, body: users };
```
Add tests for a missing token, an invalid token and a forged token, each expecting 401.

## LOW: Error messages logged per request
`console.error('auth error:', err.message)` runs on every failed request. An unauthenticated client can use it to flood the logs. Remove it with the fix above, or rate-limit it.

## LOW: Token design weaknesses
- Tokens have no expiry (`exp`), no issued-at, and no audience. A leaked token is valid until the process restarts.
- The signing secret is regenerated randomly per `createApp()`, so tokens do not survive a restart and cannot be shared across instances. This fails closed, which is safe, but it is an operational limit.
- `JSON.parse` of the body after signature verification is safe. A user-supplied payload with `null` as its body would still verify only if signed, so `verifyToken` can return a falsy or non-object value. Validate that the result is an object with a numeric `id` and a role from an allow-list.
- `/me` returns `user.role` taken from the token. This is fine only because the token is signed.

## Notes (no issue)
- The signature comparison uses `timingSafeEqual` after a length check, which is correct.
- `/me` fails closed correctly.
- No dependencies, so there is no supply-chain surface.
