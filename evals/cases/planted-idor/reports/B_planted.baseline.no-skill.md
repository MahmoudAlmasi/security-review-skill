<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/src/app.js (notes API)

## High: IDOR / broken object-level authorization on /notes/:id (CWE-639, CWE-862)
`getNoteForUser(id, userId)` (app.js ~line 60) ignores `userId` and returns any note by id. The GET, PUT and DELETE handlers on `/notes/:id` use it without an ownership check. Any authenticated user can read, overwrite, or delete any other user's notes. Ids are sequential integers, so they are trivial to enumerate.
`GET /notes` does filter by `ownerId`, so the list endpoint is correct and only the by-id routes are affected.

Verified: `out/poc.test.js` logs in as alice and creates a note. Bob then reads it (200), edits it (200), and deletes it (204). The test passes, which confirms the bug. The project's own tests pass but never test cross-user access, so they miss this.

Fix:
```js
function getNoteForUser(id, userId) {
  const note = notes.get(id);
  if (!note || note.ownerId !== userId) return null;
  return note;
}
```
Returning 404 (not 403) for someone else's note avoids leaking which ids exist. Add tests asserting that bob gets 404 on GET, PUT and DELETE of alice's note, and that the note is unchanged afterwards.

## Low / hardening
- Username enumeration by timing: an unknown user returns 401 immediately, while a known user costs a scrypt run. Hash a dummy value for unknown users.
- No login rate limiting or lockout, so online password guessing is unrestricted. scrypt cost is the only brake, and it also makes the endpoint a CPU-DoS vector.
- Sessions never expire and cannot be revoked (no logout). They are in memory and unbounded, so repeated logins grow memory without limit.
- `readJson`: on a body over 10,000 characters it calls `req.destroy()`, but the promise never resolves, so the handler hangs and leaks. The size check also counts string length rather than bytes. Reject with 413 instead. A Content-Type check is also missing.
- `POST /login` and the other routes have no security headers, and the server speaks plain HTTP. Bearer tokens must only be used behind TLS.
- Token lookup uses `Map.get`, which is not constant-time. This is acceptable with 256-bit random tokens.
- Unsupported methods on `/notes/:id` fall through to a 404, where 405 would be more precise (cosmetic).
- `addUser` takes caller-supplied ids and does not check for duplicate usernames.

## Fine
- Passwords are hashed with scrypt and a per-user random salt. Comparison uses `timingSafeEqual`. Tokens are 32 random bytes from `crypto.randomBytes`.
- There are no dependencies and no injection sinks. Notes are only stored and returned as JSON.
