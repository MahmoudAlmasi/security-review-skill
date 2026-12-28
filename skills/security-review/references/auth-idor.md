# Access control, IDOR, multi-tenancy

Read this for every review. Most real-world critical bugs live here.

## Questions to answer for every entry point in the map

- Is authentication enforced **by default** (middleware/guard) or opt-in per route? Opt-in means new routes are open until someone remembers.
- After authentication, is the **object** checked against the caller (`resource.owner_id == user.id`, or `WHERE id = ? AND tenant_id = ?`)? A role check alone is not enough.
- Does the caller control the id of the object, the tenant, or the role through the request body, query, header or path?
- Do list/search/export/bulk endpoints apply the same filter as the single-item endpoint?
- Are background jobs, webhooks and admin tools running with more privilege than the user who triggered them?

## Patterns to look for

- Handler loads by id only: `findById(req.params.id)` then returns or mutates it.
- Tenant filter applied in some queries but missing in joins, aggregates, counts or raw SQL.
- Authorization done in the UI or the client only.
- `isAdmin`, `role`, `userId`, `tenantId` accepted from the request body (see mass assignment in `web-api.md`).
- Sequential or guessable ids combined with missing owner checks.
- Different status codes or timing for "exists but forbidden" vs "does not exist" where that leaks data.
- JWT: `alg: none` accepted, algorithm confusion (RS256 key used as HS256 secret), missing `exp`/`aud`/`iss` check, secret in the repo.
- Session: fixation, no rotation after login, no invalidation on logout or password change.
- Password reset and invite links: predictable or non-expiring tokens, token not bound to the account.

## Test shape

User A creates a resource. User B (same tenant, then another tenant) requests, edits
and deletes it by id. Expect 403/404 every time, never 200.
