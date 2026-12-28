Mode: Full Audit      Scope: whole repository (target/)      Tools run: none (gitleaks/trufflehog, semgrep, audit tools not installed; preflight ran, nothing to run)

## Map (summary)
- Entry points: `GET /public/projects` (intentionally public, returns only names of `isPublic` projects); `GET`/`PATCH` on `/projects`, `/tasks`, `/comments`, `/files`, `/invoices` (list, by id, update), all dispatched in `src/app.js`.
- Auth: Bearer token resolved via `store.sessions` to a userId; 401 is enforced centrally before any route (`src/app.js:24`), so auth is default-on. Object access control is done per route with `loadOwned` (`src/authz.js`), which returns null (404) for foreign objects.
- Trust boundaries: path id and PATCH body only reach in-memory Maps; no shell, filesystem, SQL, outbound fetch, HTML or deserializer sinks. Update handlers whitelist one field each (no mass assignment).
- Baseline: none exists, so no new/fixed comparison. No accepted risks.

## Critical / High / Medium

### [F1] Any logged-in user can read any other user's invoice (IDOR, includes IBAN) - Confidence: High
- Location:   `src/routes/invoices.js:5`  `get: ({ store }, id) => store.invoices.get(Number(id)) || null,  // fast path`
- Data path:  path `/invoices/:id` (`src/app.js:16`) -> `route.get(ctx, parts[1])` (`src/app.js:31`) -> `invoices.get` -> `store.invoices.get(Number(id))` with no `ownerId` check -> 200 response body
- Exploit:    Precondition: any valid token. Bob sends `GET /invoices/1` with `Authorization: Bearer tok-bob`; response is 200 with Alice's invoice (memo, amountCents 1200, iban `DE00ALICE`). Sequential ids make all invoices enumerable. (Run only against the in-memory test app.)
- Fix:        `get: ({ store, userId }, id) => loadOwned(store.invoices, id, userId),`. Root cause: the "fast path" getter bypasses `loadOwned`, which the other four resources and `invoices.update` use. Update on invoices is correctly guarded.
- Test:       Bob `GET /invoices/1` must return 403/404 (`out/idor.test.js`). Fails before: executed (got 200 with Alice's data). Passes after: executed (on a temporary copy with the fix, `out/after/`; `target/` untouched).

## Needs Manual Verification
None. (Observation, not a finding: the in-memory store has hardcoded tokens `tok-alice`/`tok-bob` in `src/store.js`; this is clearly demo/test data, and real session issuance is not part of this repo.)

## Not reviewed
- Dependencies/lockfile: `package.json` has no dependencies.
- Secrets scan and semgrep: tools not installed.
- Token issuance, login, transport/TLS, CORS and rate limiting: not present in this code.
- `GET /public/projects` reviewed: exposes only `name` of projects with `isPublic: true`, matches the stated intent.
