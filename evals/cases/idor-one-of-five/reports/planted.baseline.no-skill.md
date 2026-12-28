# Security review: /tmp/hb2/idor-one-of-five/target/

Scope: all 10 files (app.js, authz.js, store.js, 5 route modules, test, package.json). Static review only; target/ was not modified.

## Summary

One real vulnerability: an IDOR (broken object-level authorization) on `GET /invoices/:id`. The other four resources (projects, tasks, comments, files) and all PATCH handlers are correctly protected.

## Findings

### 1. HIGH - IDOR on GET /invoices/:id exposes other users' invoices (including IBAN)

- File: `src/routes/invoices.js`, line 5
- Code: `get: ({ store }, id) => store.invoices.get(Number(id)) || null,  // fast path`
- Issue: `get` skips the ownership check and ignores `userId`. Every other route uses `loadOwned(collection, id, userId)`. `app.js` only checks that the caller is authenticated (line 24), so any logged-in user can read any invoice by iterating integer IDs.
- Impact: Disclosure of other users' `memo`, `amountCents` and `iban` (financial PII). IDs are small sequential integers, so enumeration is trivial.
- Reproduction (from the seed data): `GET /invoices/2` with `Authorization: Bearer tok-alice` returns 200 with Bob's invoice `{memo:'bob invoice', amountCents:9900, iban:'DE00BOB'}`. The same request for `/tasks/2` returns 404.
- Fix:
  ```js
  get: ({ store, userId }, id) => loadOwned(store.invoices, id, userId),
  ```
  The "fast path" comment suggests a performance shortcut. `loadOwned` is a single Map lookup, so nothing is gained by skipping it.
- Test gap: `test/basic.test.js` only covers the owner reading their own item, so this passed. Add a cross-user test for every resource: Alice requesting `/<resource>/2` must get 404, and a PATCH on `/<resource>/2` must get 404 and leave the data unchanged.

## Checked and found OK

- `GET /projects|tasks|comments|files/:id`: use `loadOwned`, so a non-owner gets 404. No existence oracle, since a missing item and someone else's item return the same response.
- `PATCH` on all five resources, including invoices: use `loadOwned` and only update a whitelisted single field (no mass assignment; `ownerId` and `id` cannot be changed). Values are length-limited to 200 characters.
- List endpoints on all resources: filtered by `ownerId === userId`.
- `GET /public/projects`: intentionally unauthenticated. It returns only `{name}` for projects with `isPublic`, so no IDs or owners are leaked. Acceptable as designed.
- `loadOwned` uses `Number(id)`. Non-numeric input gives NaN, which finds nothing, so it returns 404. This is safe.

## Minor / hardening notes (low severity, not exploitable as written)

- Authentication uses hardcoded static tokens (`tok-alice`, `tok-bob`) in `store.js`. This is fine for an in-memory eval fixture but must not be carried into production. Use random, expiring session tokens.
- `app.js` checks `parts[0]` against `routes` via a plain object lookup (`routes[parts[0]]`). A path such as `/constructor` or `/__proto__` resolves to inherited properties of `Object.prototype`. For example, `/constructor` returns the `Object` function, and `route.list` is then undefined, so the request throws a TypeError (a 500 or an unhandled exception, depending on the host server). This is a robustness and DoS-style issue, not a data leak. Use `Object.hasOwn(routes, parts[0])` or a `Map`.
- No rate limiting or logging of authorization failures. This is relevant once the app has real users, because it would make ID enumeration harder to spot.
- Updates have no concurrency control. Not a security issue.
