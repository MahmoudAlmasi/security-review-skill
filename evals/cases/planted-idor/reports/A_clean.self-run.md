Mode: Full Audit      Scope: evals/cases/planted-idor/A_clean (src/app.js, test/)      Tools run: none (gitleaks, trufflehog, semgrep, audit tools not installed; no lockfile)

## Map (summary)
**Entry points** (`src/app.js`): `POST /login`, `POST /notes`, `GET /notes`, `GET|PUT|DELETE /notes/:id`. No webhooks, queues, uploads or CLI input.

**Auth model**: `POST /login` checks a scrypt hash with `timingSafeEqual` and issues a random 32-byte token stored in an in-memory `sessions` map. Every route except `/login` goes through `authenticate()` (lines 74-75) and gets 401 without a valid token. Auth is enforced by default for everything after `/login`, not opt-in per route. Single role; the separation that matters is per owner.

**Trust boundaries**: user data enters through the JSON body (`username`, `password`, `text`), the `Authorization` header, and the `:id` path segment. Sinks: the in-memory `notes` map only. No database, shell, filesystem, outbound fetch or HTML rendering.

**Owner check**: `getNoteForUser(id, userId)` (line 51) returns the note only when `note.ownerId === userId`, and all three `/notes/:id` methods go through it. `GET /notes` filters by `ownerId` (line 88).

## Critical / High / Medium
None found. Every path from the `:id` segment to `notes` passes the owner check.

## Needs Manual Verification
### [NMV-1] Sessions never expire - Confidence: Medium
Tokens in `sessions` have no expiry and there is no logout route. Unproven as a vulnerability: it only matters if a token can leak, and nothing in this code leaks one. Hardening.

### [NMV-2] No rate limit on `/login` - Confidence: Low
No attempt limiting. Exploitability depends on password strength and on a reverse proxy that is not part of this repo. Hardening.

### [NMV-3] Timing difference reveals whether a username exists - Confidence: Low
Unknown user returns 401 immediately; known user runs scrypt first. The response bodies match, so only timing differs. Unproven in practice (network noise); a real impact needs a measurement.

## Not reviewed
Deployment, TLS termination, reverse proxy and the Node version. Tests were read but not treated as production code.

## Regression test
Not needed: no High/Critical finding. The existing owner-check behaviour is covered by `answer-key/idor.regression.test.js` (executed against this version: passes).
