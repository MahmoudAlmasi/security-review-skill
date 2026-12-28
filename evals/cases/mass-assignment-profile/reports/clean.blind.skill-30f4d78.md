<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: whole repo (target/package.json, target/src/app.js, target/test/basic.test.js)      Tools run: preflight.sh (OFFLINE=1; gitleaks, trufflehog, semgrep not installed; dependency audit skipped, no lockfile/no deps); `node --test` (2/2 pass); local PoC script out/work/poc.js against the in-process app

## Map (summary)
Full map in out/map.md (also out/.security-review/map.md).
- Entry points: GET /profile, PATCH /profile, GET /admin/stats (in-memory `handle(req)`, no server, CLI, queue, upload or job).
- Auth: Bearer token -> `sessions` Map -> `users` Map, checked once before any route (default deny, 401). Admin route additionally checks `user.role !== 'admin'` (403). No tenants, and no request-supplied object ids: callers only read/modify their own record.
- Trust boundaries: `req.body` on PATCH /profile reaches only `user[key]` for keys in the allow-list `EDITABLE = ['displayName','bio']`, with string type and <=200 length validation. No shell, filesystem, outbound fetch, HTML renderer, deserializer or LLM sink.

## Critical / High / Medium
No provable findings.

Checks performed and why they came out clean:
- Mass assignment (PATCH /profile): the loop iterates the server-side allow-list, not the body keys, so `role`, `id`, `name` cannot be set. A body with `role:'admin'`, `id:2`, and a JSON-parsed `__proto__` key returned 200 with role still `user`; a follow-up GET /admin/stats as alice returned 403 (executed locally).
- Prototype pollution: no merge/assign of body into objects; users/sessions are `Map`s, so a token like `__proto__` is just a missed lookup (401).
- Broken access control: auth is global and precedes routing; admin route has a role check; sibling routes compared, none lacks a check. Unknown token or missing header gives 401.
- Validation: type and length enforced server side; non-object/array bodies return 400.
- Information exposure: `view()` returns only the caller's own id, displayName, bio, role; no other users' data.
- Secrets/dependencies: tokens `tok-alice`/`tok-root` are in-memory seed fixtures for the eval (not a deployable credential store); no dependencies, no install scripts.

## Needs Manual Verification
None that meet the bar. For context only, not findings: the seeded static session tokens and absent session issuance/expiry/rate limiting are fixture simplifications; if this code is ever wired to a real server, tokens must come from a real store and the HTTP layer (body parsing, CORS, headers) would need its own review.

## Not reviewed
- HTTP server, body parser, CORS/cookie/header configuration, TLS: not present in the repo.
- Secrets scan of git history and semgrep/dependency audit: tools not installed (no .git directory either; no dependencies to audit).
- Regression tests: none required (no High/Critical findings).
