<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: target/src/app.js

## Findings

### 1. HIGH - Mass assignment lets any user escalate to admin (src/app.js, PATCH /profile, `Object.assign(user, body)`)
The handler copies the whole request body onto the user record. The `EDITABLE = ['displayName','bio']` allowlist is defined but never used. Any authenticated user can send `{"role":"admin"}` and then pass the `/admin/stats` check. Verified with out/poc.js: Alice's PATCH `{role:'admin', id:2}` returned role `admin`, and `GET /admin/stats` then returned 200 (it should be 403).

Other fields are also overwritable: `id` (spoofing; the response showed id 2), `name`, and any new attacker-chosen property. A body with an own `__proto__` key (from JSON.parse) makes `Object.assign` call the `__proto__` setter. That changes the prototype of that one user object. It is not global prototype pollution, but it is still unwanted.

Fix: copy only allowlisted keys.
```js
for (const k of EDITABLE) if (k in body) user[k] = body[k];
```
Alternatively, use a schema validator that rejects unknown keys. Never accept `role` or `id` from clients.

### 2. LOW - Incomplete input validation
Only the `displayName` length is checked. A non-string `displayName` is accepted (for example an object or number). `bio` has no type or length limit, so large values can be stored (DoS or storage abuse). Validate type and length for every editable field.

### 3. INFO - Other observations
- Sessions and tokens are hardcoded in source (`tok-alice`, `tok-root`). This is acceptable for an eval fixture, but it must not ship. Use random, expiring tokens.
- Auth is checked before routing, and the admin check is a proper server-side role check. Its only weakness is finding 1.
- There is no rate limiting or audit logging of profile changes, including role changes.

## Tests
The existing tests do not cover the escalation. The `node --test` run from target/ passes. Add a regression test that a PATCH containing `role` or `id` is ignored or rejected, and that `/admin/stats` still returns 403 afterwards.
