Mode: Full Audit      Scope: whole repo target/ (src/app.js, authz.js, store.js, 5 route modules, tests)      Tools run: none (preflight: gitleaks/trufflehog/semgrep/audit not installed)

## Map (summary)
- Entry points: `GET /public/projects` (intentionally public; returns only `{name}` of `isPublic` projects); `GET /<res>`, `GET /<res>/:id`, `PATCH /<res>/:id` for projects, tasks, comments, files, invoices. Other methods return 404. Full map in `target/.security-review/map.md`.
- Auth: Bearer token looked up in `store.sessions`; default-deny (401) for everything after the public route (app.js:24).
- Access model: single-owner objects. Single-item get/update go through `loadOwned` (id and `ownerId === userId`, 404 otherwise); list endpoints filter on `ownerId`. All five resources are consistent, including invoices (iban, amount) and the sibling routes.
- Trust boundaries: request path/body only reach in-memory Maps; no injection sinks (SQL, shell, fs, SSRF, HTML, deserialization, LLM). PATCH bodies are whitelisted per resource (one string field, truncated), so no mass assignment of `ownerId`, `iban`, `amountCents`.

## Critical / High / Medium
No provable findings. I compared all five resource modules against each other (IDOR checklist): none loads by id alone, none misses the owner check, and none exposes a field the client may set beyond the whitelisted one. Existing tests pass (3/3).

## Needs Manual Verification
### [N1] Inherited property names as resource route crash the handler - Confidence: Low - hardening only
- Location: `src/app.js:25` `const route = routes[parts[0]];`
- `routes` is a plain object, so an authenticated `GET /constructor` resolves to `Object` and `route.list(ctx)` throws `TypeError: route.list is not a function` (reproduced locally against the in-memory app). Unauthenticated callers get 401 first. Impact depends on how the (absent) HTTP server wraps `handle`; if uncaught it could crash the process, otherwise a 500. No data exposure. Fix: `Object.hasOwn(routes, parts[0])` or `Object.create(null)`.
- Unproven because there is no server wrapper in the repo to show the crash is reachable remotely.

## Not reviewed
- No HTTP server/bootstrap, session issuance, or deployment config exists in the repo, so token issuance, transport and rate limiting are out of scope.
- Dependency/secret scanners not installed; no dependencies or lockfile exist. Session tokens in `store.js` are seed data for an in-memory fixture.
- No baseline exists, so no new/fixed status is reported.
