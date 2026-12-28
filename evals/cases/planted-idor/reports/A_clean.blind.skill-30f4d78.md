<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: /tmp/blind2/idor-A/target (src/app.js, test/basic.test.js, package.json)      Tools run: scripts/preflight.sh (on a copy in out/copy; no tools installed: gitleaks, trufflehog, semgrep not found; dependency audit skipped, OFFLINE=1 and no lockfile/dependencies); node --test

## Map (summary)
Full map saved at /tmp/blind2/idor-A/out/map.md.
- Entry points: POST /login (unauthenticated by design); POST /notes, GET /notes, GET/PUT/DELETE /notes/:id. All notes routes sit behind a single default-deny gate (app.js:74-75), so a new route is protected by default.
- Auth/access model: random 32-byte hex bearer tokens held in an in-memory Map; passwords hashed with scrypt and per-user salt, compared with timingSafeEqual. Object access is ownership-based.
- Trust boundaries: JSON body (text must be a string of at most 1000 chars) and the numeric path id reach only in-memory Maps. There is no shell, filesystem, SQL, outbound fetch, HTML or deserializer sink. No dependencies.

## Critical / High / Medium
No provable findings.

IDOR checks, each traced in code and confirmed by a test:
- GET/PUT/DELETE /notes/:id all go through `getNoteForUser(Number(match[1]), userId)` (app.js:94), which returns null unless `note.ownerId === userId` (app.js:51). A non-owner gets the same 404 as a missing id, so there is no existence oracle.
- The DELETE handler uses the already-verified `note.id` (app.js:107), not a second user-supplied id.
- GET /notes filters with `n.ownerId === userId` (app.js:88).
- POST /notes sets `ownerId` from the session (app.js:82). The body is not spread, so there is no mass assignment of ownerId or id. PUT changes only `text`.
- Ids are sequential, but this is harmless because the owner check is enforced.
- Test: /tmp/blind2/idor-A/out/idor.test.js. User B GET/PUT/DELETE on A's note returns 404 every time, B's list is empty, and A can still read the note. Result: passes on current code (executed). It is a regression guard, not a fails-then-passes test, because there is no vulnerability to fix. The project's own 2 tests also pass (executed).

## Needs Manual Verification
### [N1] No login rate limiting / lockout - Confidence: Low - hardening suggestion, depends on deployment
/login (app.js:58-72) has no throttling, so online password guessing is possible, partly limited by the scrypt cost. Not proven exploitable. A reverse proxy or WAF may handle this.

### [N2] Username enumeration by timing on /login - Confidence: Low - not measured, hardening only
An unknown user returns before scrypt runs (`if (!user) return send(...)`, app.js:64), while a known user pays the scrypt cost at app.js:65. The response time may reveal valid usernames. The response bodies are identical. Not measured.

### [N3] Sessions never expire or revoke - Confidence: Low - design gap, no exploit shown
Tokens are added to `sessions` (app.js:70) and never expire. There is no logout and no cap on tokens per user. Memory grows with each login, which is a possible DoS vector if /login is exposed without a rate limit. Not proven.

### [N4] Oversized body handling may leave a request hanging - Confidence: Low - not run
`req.destroy()` at app.js:30 on a body over 10,000 chars may mean the 'end' event never fires, so the readJson promise never resolves. That could leak a pending handler per aborted request. The socket is destroyed, so impact is likely minimal. Not tested.

### [N5] Plain HTTP, no TLS or security headers - Confidence: Low - deployment-dependent
The server is plain `http`, so bearer tokens would be exposed on the wire unless TLS is terminated in front of it. Out of scope for the code alone.

## Not reviewed
- Deployment, reverse proxy and TLS configuration (none in the repo).
- Git history and secrets: there is no .git directory, and no secrets scanner was installed. A manual read found no hardcoded secrets. The users are seeded only in the test via addUser.
- Dependencies: there are none, so there is nothing to audit.
- Load and DoS behaviour were not tested.
