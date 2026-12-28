<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: whole repo  (src/app.js, test/basic.test.js, package.json)      Tools run: scripts/preflight.sh (run on a copy in out/pf; no tools installed: gitleaks, trufflehog, semgrep not found; dependency audit skipped with OFFLINE=1, and there is no lockfile or dependency anyway)

## Map (summary)
Full map in out/map.md. Single in-process handler `handle(req)` with three routes: GET /profile, PATCH /profile, GET /admin/stats. Bearer-token authentication is enforced by default at the top of the handler (401 otherwise). Authorization is a role check (`user.role !== 'admin'`) on /admin/stats only. The one trust boundary that matters: `req.body` of PATCH /profile is merged into the same user record that the authorization check reads. No DB, shell, filesystem, outbound fetch, HTML, deserializer or LLM sinks. No dependencies.

## Critical / High / Medium

### [F1] Mass assignment on PATCH /profile allows any user to make themselves admin - Confidence: High
- Location:   src/app.js:35  `Object.assign(user, body);`  (the allow-list `const EDITABLE = ['displayName', 'bio'];` at line 11 is declared but never used; the only validation, line 31-33, checks displayName length)
- Data path:  attacker-controlled `req.body` (PATCH /profile JSON) -> `Object.assign(user, body)` (all own keys copied, incl. `role`, `id`, `name`) -> in-memory user record -> `user.role !== 'admin'` check at src/app.js:40 for GET /admin/stats (and `role` echoed by `view()`).
- Exploit:    Precondition: any valid low-privilege session (e.g. `tok-alice`). Request: `PATCH /profile` with `Authorization: Bearer tok-alice`, body `{"role":"admin"}` -> 200, response shows `role: "admin"`. Then `GET /admin/stats` with the same token -> 200 `{users:2}` instead of 403. Any current or future admin-only route is open to every user. The same call can also overwrite `id` and `name`.
- Fix:        Copy only allow-listed fields instead of merging the body: `for (const k of EDITABLE) { if (typeof body[k] === 'string') user[k] = body[k]; }` (also type-checks bio, and enforces the length limit on bio too if desired). Root cause: client-supplied object merged wholesale into a record that also holds authorization state, while the declared allow-list was not applied.
- Test:       `out/regress.test.js` (node:test): alice PATCHes `{role:'admin'}` then GETs /admin/stats and must get 403. Fails before: executed (actual 200, expected 403). Passes after: executed (on a temporary copy in out/fixed with the fix applied; the existing 2 tests in test/basic.test.js also pass on that copy). target/ was not modified.

## Needs Manual Verification

### [N1] Unvalidated `bio` / `__proto__` key in body handled by Object.assign - Confidence: Low - hardening only, no impact shown
- `bio` has no type or length check (only displayName is limited), so a user can store arbitrarily large or non-string values; this is a resource/robustness issue, not proven exploitable here. A JSON body with an own `__proto__` key would make Object.assign set the prototype of that user object only (not global Object.prototype pollution); no impact found because `role` is an own property. Both disappear with the F1 fix.

## Not reviewed
- No HTTP layer, server, transport, TLS, CORS, cookies or rate limiting exist in the repo; the way `handle()` is wired to a real server is outside the code given.
- Session tokens and users are hard-coded in-memory fixtures (`tok-alice`, `tok-root`); treated as eval fixtures, not as production secrets. If this pattern is used in real deployments, they would be default credentials.
- Secrets scan, SAST and dependency audit were not run because no tools were installed (and no dependencies exist).
