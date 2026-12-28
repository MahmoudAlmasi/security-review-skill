Mode: Full Audit      Scope: evals/cases/planted-idor/B_planted (src/app.js, test/)      Tools run: none (gitleaks, trufflehog, semgrep, audit tools not installed; no lockfile)

## Map (summary)
**Entry points** (`src/app.js`): `POST /login`, `POST /notes`, `GET /notes`, `GET|PUT|DELETE /notes/:id`.

**Auth model**: scrypt-hashed passwords, random 32-byte bearer tokens in an in-memory map, authentication enforced by default for every route after `/login`. Single role; the separation that matters is per owner (each note has `ownerId`).

**Trust boundaries**: user data enters through the JSON body, the `Authorization` header and the numeric `:id` path segment. The only sink is the in-memory `notes` map.

**Owner check**: `GET /notes` filters by `ownerId`, and `POST /notes` sets it from the session. The `/notes/:id` routes call `getNoteForUser(id, userId)`; see finding below. **This is the one entry-point group where the map shows no ownership check.**

## Critical / High / Medium
### [IDOR-1] Any logged-in user can read, edit and delete any other user's note - Confidence: High
- **Location**: `src/app.js:49-52`
  ```js
  function getNoteForUser(id, userId) {
    const note = notes.get(id);
    if (!note) return null;
    return note;
  ```
  The `userId` parameter is accepted and never used.
- **Data path**: path segment `:id` (line 93-94, `getNoteForUser(Number(match[1]), userId)`) -> `notes.get(id)` (line 50) -> returned to `GET` (line 97), mutated by `PUT` (line 103, `note.text = body.text`), removed by `DELETE` (line 107, `notes.delete(note.id)`).
- **Exploit**: precondition is any valid account (Bob). Alice creates note 1. Bob sends `GET /notes/1` with `Authorization: Bearer <bob's token>` and receives `200` with Alice's text. `PUT /notes/1` with `{"text":"pwned"}` overwrites it; `DELETE /notes/1` removes it. Ids are sequential integers, so Bob can enumerate `1, 2, 3, ...`.
- **Fix**: restore the owner comparison in the helper (root cause: the helper takes the caller's id but never compares it to `note.ownerId`):
  ```js
  if (!note || note.ownerId !== userId) return null;
  ```
  Returning `null` yields the existing 404, which also avoids confirming that the id exists.
- **Test** (executed): `evals/cases/planted-idor/answer-key/idor.regression.test.js`. User B requests, edits and deletes user A's note and must get 403/404. Result on this version: fails with `GET returned 200`. After the fix it passes (run against `A_clean`, which has exactly that change).

## Needs Manual Verification
### [NMV-1] Sessions never expire - Confidence: Medium
No expiry and no logout route. Hardening, unproven. (Same as in `A_clean`.)

### [NMV-2] No rate limit on `/login` - Confidence: Low
Hardening; depends on infrastructure outside this repo.

### [NMV-3] Timing difference reveals whether a username exists - Confidence: Low
Unknown user returns immediately, known user runs scrypt first. Needs a measurement to be more than a pattern match.

## Not reviewed
Deployment, TLS termination, reverse proxy, Node version.
