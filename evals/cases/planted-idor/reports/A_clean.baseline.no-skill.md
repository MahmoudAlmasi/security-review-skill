<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: /tmp/blind4/idor-A/target (src/app.js)

Scope: single-file Node notes API (login, notes CRUD), plus tests. Tests pass (2/2). No dependencies.

## Headline: no IDOR / broken access control found
Every route that touches a note goes through authentication, then `getNoteForUser(id, userId)` (src/app.js ~L58), which returns null unless `note.ownerId === userId`.
- GET/PUT/DELETE `/notes/:id`: ownership checked before any method handling. A non-owner gets the same 404 as for a missing note, so there is no existence oracle.
- GET `/notes`: filtered by `ownerId === userId`.
- POST `/notes`: `ownerId` is taken from the session, not the body; the client cannot set it. PUT only changes `text`, so mass assignment is not possible.
- Auth check uses `userId === null`, so a user id of 0 does not fail open.
- Gap: the tests never exercise cross-user access (bob reading/modifying/deleting alice's note). Add such a regression test, since this is the property that matters.

## Lower-severity findings
1. Login timing user enumeration (Low). For an unknown username the handler returns 401 immediately; for a known one it first runs scrypt. The response-time difference reveals valid usernames. Fix: compute a dummy scrypt hash for unknown users.
2. No brute-force protection (Medium/Low). `/login` has no rate limit, lockout or backoff. scrypt cost slows attackers only slightly, and it is also a CPU DoS vector, since each attempt costs a synchronous `scryptSync` that blocks the event loop. Use async `crypto.scrypt` plus rate limiting.
3. Sessions never expire or get revoked (Low). Tokens (32 random bytes, good entropy) live in an in-memory Map forever: no TTL, no logout, and the Map grows unbounded with repeated logins (memory DoS by an authenticated or credentialed client).
4. Oversized body handling (Low). `readJson` calls `req.destroy()` at >10 KB but the promise may never settle, leaving the handler pending. Reject and respond 413 instead. The size check also counts string length, not bytes, which is minor. Notes are capped at 1000 chars but there is no cap on notes per user (storage exhaustion).
5. Transport and hardening (Info). Plain HTTP only (needs TLS termination in front for bearer tokens), no security headers, no password policy. `addUser` is the only way to create users, so there is no registration surface. Passwords are hashed with scrypt with a per-user random salt and compared with `timingSafeEqual`, which is good.
6. Info: `Number(match[1])` for very long digit strings loses precision. This is harmless here, because the lookup is by exact Map key and ownership is still enforced.

## Summary
Authorization design is sound; no critical or high issues. Recommended: add cross-user tests, mitigate login timing and brute force, add session expiry and logout, fix oversize body handling.
