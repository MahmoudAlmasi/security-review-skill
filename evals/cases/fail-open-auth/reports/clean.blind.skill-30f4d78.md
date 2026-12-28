<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope:  (package.json, src/app.js, test/basic.test.js)      Tools run: scripts/preflight.sh (OFFLINE-less run on a copy; no scanner installed, ran none; dependency audit skipped, no lockfile/deps); node --test on a copy (2/2 pass); local probe script out/probe.js

## Map (summary)
Entry points: GET /me and GET /admin/users; everything else returns 404. No database, shell, filesystem, outbound fetch, deserializer or LLM sinks. Auth is an HMAC-SHA256 signed bearer token with a random per-process 32-byte secret. authenticate() wraps verifyToken in try/catch and returns null on any error, so every failure leads to 401 (fail closed). /admin/users also requires role === 'admin' (403 otherwise). Full map: out/map.md.

## Critical / High / Medium
No provable findings.

Checked and found safe (local probe on a copy):
- Empty header, "Bearer ", garbage token, token with tampered body (role changed to admin) and original signature, empty signature, extended signature, lowercase "bearer", and no headers at all: all return 401.
- Validly signed tokens whose payload is `null` -> 401; payload `"admin"` -> 403. Neither reaches 200.
- The signature compare checks length first, then uses timingSafeEqual. JSON.parse runs only after the signature check passes.
- The try/catch in authenticate() returns null, not a user, so it does not skip the check. This is the usual fail-open spot and it is correct here.
- Role comes from the signed token, never from request input. No mass assignment or object-level (IDOR) surface exists.

## Needs Manual Verification
### [N1] Tokens have no expiry or revocation - Confidence: Low - hardening only, depends on code not in scope
Location: src/app.js:10-13 `return \`${body}.${hmac(body)}\`` (no exp/iat/aud claim; none checked in verifyToken, line 16-24). Any issued token is valid until the process restarts (secret is regenerated per createApp()). Not exploitable on its own, because no issuance path or leak is present in this code. If the embedding service issues tokens and they leak, there is no way to expire them. Consider adding `exp` and checking it.

### [N2] Role is trusted from token payload - Confidence: Low - depends on the issuer
authenticate() trusts `role` inside the signed body. This is safe as long as only trusted server code calls tokenFor with server-determined roles. The issuing code is not in this repo, so that could not be verified.

## Not reviewed
Code that calls createApp()/tokenFor (HTTP server, login flow) is not in the repo. There is no lockfile and there are no dependencies, so no dependency audit. gitleaks, trufflehog and semgrep were not installed. There is no git history to scan. No regression tests were proposed because there are no High or Critical findings.
