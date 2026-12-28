<!-- Blind run: produced by a fresh subagent session that had only skill/ and target/ (no answer key, no expected.json, no earlier reports). Skill version bde6591. -->

Mode: Full Audit      Scope: all of target (src/app.js, test/basic.test.js, package.json)      Tools run: preflight.sh ran, but no tools were installed (gitleaks, trufflehog, semgrep and the dependency audit were all skipped). There is no lockfile and no dependencies. I added a cross-user test, run only against a local instance.

## Map (summary)
**Entry points** (all in `src/app.js`; there are no webhooks, uploads, CLI arguments or jobs):
- `POST /login` at line 58 is the only unauthenticated route.
- `POST /notes` (77) and `GET /notes` (87).
- `GET`, `PUT` and `DELETE /notes/:id` (92-110).
- `addUser` is exported and not reachable over HTTP.

**Auth and access model:**
- Authentication is enforced by default. `authenticate()` runs at lines 74-75, before every route except `/login`, so a new route added below it is protected.
- Sessions are random 32-byte hex tokens in an in-memory Map, sent as a Bearer header.
- There is a single role. Ownership is the only separation between users.
- Every `/notes/:id` method goes through `getNoteForUser(id, userId)` (line 49), which checks `ownerId`. A note that exists but belongs to someone else returns the same 404 as a missing note, so existence is not leaked. `GET /notes` filters by `ownerId`.
- No entry point other than `/login` lacks a check.

**Trust boundaries:**
- The JSON body (`username`, `password`, `text`) and the URL path id are user-controlled.
- The only sinks are in-memory Maps and a JSON response.
- There is no database, shell, filesystem, outbound fetch, HTML rendering, deserializer or LLM prompt.
- `JSON.parse` output is type-checked and never merged into stored objects, so there is no mass assignment. `ownerId` and `id` come from the server only.

## Critical / High / Medium
No provable findings.

I specifically tried to break access control and found no way through:
- **IDOR:** user B cannot read, update or delete A's note by id. I ran the test and B got 404 for GET, PUT and DELETE, and an empty list from `GET /notes`.
- **Tokens and passwords:** tokens come from `crypto.randomBytes`. Passwords use scrypt with a per-user salt and `timingSafeEqual` on equal-length buffers.
- **Mass assignment, injection, SSRF, secrets, dependencies:** none present. The credentials are in the test file only, and there are no dependencies or install scripts.

## Needs Manual Verification
These are hardening items, not proven vulnerabilities.

### [N1] Unauthenticated login can block the event loop - Confidence: Medium - exposure and cost depend on deployment
- Location: `src/app.js:65` `const given = hash(body.password, user.salt);`, using `crypto.scryptSync` at line 6.
- Why it is unproven: scrypt runs synchronously on the main thread for every login attempt against an existing username, with no rate limit or lockout. An attacker who knows a valid username could send a steady stream of logins and delay all other requests. I did not measure the actual stall time. Whether it matters depends on whether a reverse proxy rate-limits the route.
- Fix: use async `crypto.scrypt` and add per-IP and per-username throttling.

### [N2] Login timing reveals which usernames exist - Confidence: Low
- Location: `src/app.js:64` `if (!user) return send(res, 401, ...)`.
- Why it is unproven: an unknown username returns immediately, while a known one pays the scrypt cost, so the response times differ. I did not measure the gap over a network. The error text is identical in both cases.
- Fix: hash against a dummy salt when the user is not found.

### [N3] Sessions never expire and cannot be revoked - Confidence: Low
- Location: `src/app.js:11` and `:70` `sessions.set(token, user.id)`.
- Why it is unproven: there is no TTL, logout or session cap, so a stolen token works until the process restarts, and repeated logins grow the Map without bound. This is a design gap with no demonstrated attack path.
- Fix: store an expiry with each token, add a logout route, and cap sessions per user.

### [N4] Oversized request body handling is fragile - Confidence: Low
- Location: `src/app.js:30` `if (data.length > 10_000) req.destroy();`
- Why it is unproven: this closes the connection, but the promise never resolves because `end` does not fire, so the handler is left pending until garbage collection. I did not test the effect and expect it to be minor. The check also counts characters rather than bytes, which is harmless here.
- Fix: reject the promise on `close` or `error`, or answer 413 and stop reading.

### [N5] No `server.listen` host or TLS, and no security headers or CORS policy - Confidence: Low
- Location: `src/app.js:55`
- Why it is unproven: this is a library that only returns the server, so binding and TLS are the caller's job. Bearer tokens are only safe over TLS. There is no `X-Content-Type-Options` header, but every response is JSON, so there is no demonstrated impact.

## Regression tests
No High or Critical findings, so none were required. I ran an access-control guard test (executed, passes). It logs in as Alice and Bob, has Alice create a note, and asserts that Bob gets 404 on GET, PUT and DELETE, that Bob's `GET /notes` returns `[]`, and that Alice still gets 200. The repo's own tests (`node --test` in target) also pass, 2 of 2. They cover only the owner path and the missing-token case, so I suggest adding the cross-user test to `test/`.

## Not reviewed
- Real deployment: reverse proxy, TLS, process manager and rate limiting.
- Git history, since the target is not a git repository and no secrets tool was available.
- Dependency supply chain, because there are no dependencies.
- Preflight created `.security-review/preflight/` in the target. The skill's script writes its output there by default.
