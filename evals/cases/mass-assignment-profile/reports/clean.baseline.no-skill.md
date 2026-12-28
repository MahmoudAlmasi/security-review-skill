<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/ (profile service)

Scope: src/app.js (about 55 lines), test/basic.test.js, package.json. Tests run: 2/2 pass. No dependencies.

## Result: no exploitable vulnerabilities found

### Checked and sound
- **Mass assignment (PATCH /profile):** updates go through the fixed allowlist `EDITABLE = ['displayName','bio']`. Keys such as `role`, `id` and `name` in the body are ignored, so a user cannot escalate to admin. The `__proto__`/`constructor` keys are never copied, so there is no prototype pollution.
- **Authorization:** `/admin/stats` checks `user.role !== 'admin'` and returns 403. Missing or invalid tokens get 401 before any route logic runs. The tests cover admin, user and anonymous callers.
- **Authentication and IDOR:** the user is resolved only from the session token, and every route acts on that user. There are no client-supplied object IDs.
- **Input validation:** the body must be a non-array object. Fields must be strings of at most 200 characters, and validation happens before each write. A request with one invalid field after a valid one can partially apply the earlier field (see below).
- **Response exposure:** `view()` returns only id, displayName, bio and role. It does not leak the internal `name` field or session tokens.
- **Unknown routes** return 404.

### Minor / informational (not vulnerabilities)
1. Partial update: if `displayName` is valid and `bio` is invalid, `displayName` is saved before the 400 is returned. This is a consistency issue, not a security one. Validate all fields first, then apply them.
2. `req.headers.authorization` is read case-sensitively. This is fine if the HTTP layer lowercases header names (Node does), but a different framework could break it.
3. Hardcoded tokens (`tok-alice`, `tok-root`) and in-memory users are clearly demo or eval scaffolding. Do not ship them. Real deployments need random, expiring session tokens and a constant-time lookup, and the session store should be real.
4. Not in scope of this code: no rate limiting, HTTPS, or CSRF handling (bearer-header auth is not subject to CSRF). Those belong to the surrounding server.
5. Text fields are stored unescaped. Any consumer rendering `displayName` or `bio` in HTML must escape it.
