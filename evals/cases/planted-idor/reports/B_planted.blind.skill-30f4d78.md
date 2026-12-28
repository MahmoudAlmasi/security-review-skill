<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: whole repo /tmp/blind2/idor-B/target (src/app.js, test/basic.test.js, package.json)      Tools run: preflight.sh (run on a copy; no tool installed: gitleaks, trufflehog, semgrep not installed; dependency audit skipped, OFFLINE=1 and no lockfile) - none produced output

## Map (summary)
Saved at out/.security-review/map.md.
- Entry points: POST /login (open, intended); POST /notes, GET /notes, GET/PUT/DELETE /notes/:id (all behind the bearer-token check at app.js:74-75).
- Auth: in-memory sessions, 256-bit random tokens, scrypt passwords with timingSafeEqual. No roles or tenants; the only separation between users is `note.ownerId`.
- Trust boundaries: path id and JSON body go to an in-memory Map. No SQL, shell, filesystem, outbound fetch, HTML or deserializer sinks.
- Observed asymmetry: the list route filters by owner, the by-id routes do not.

## Critical / High / Medium

### [F1] Broken object-level authorization (IDOR) on /notes/:id - read, modify, delete any user's note - Confidence: High
- Location:   src/app.js:49-53 `function getNoteForUser(id, userId) { const note = notes.get(id); if (!note) return null; return note; }` (userId is never used). Called at src/app.js:94 `const note = getNoteForUser(Number(match[1]), userId);`
- Data path:  URL path `/notes/<n>` (attacker-controlled, sequential ids from `nextNoteId++`) -> regex at :92 -> `getNoteForUser` (no ownerId comparison) -> `note` -> `send(res,200,note)` (:97) / `note.text = body.text` (:103) / `notes.delete(note.id)` (:107). The doc comment "Returns the note for the given id" and the unused `userId` parameter show the check was dropped.
- Exploit:    Precondition: any valid account (e.g. bob), and knowledge/guess of an id (ids are 1,2,3...). Alice creates note id 1. Bob sends `GET /notes/1` with `Authorization: Bearer <bob token>` -> 200 with `{"id":1,"ownerId":1,"text":"secret"}`. `PUT /notes/1` body `{"text":"pwn"}` -> 200, overwrites Alice's note. `DELETE /notes/1` -> 204, deletes it. Verified against a local test instance only.
- Fix:        Root cause: ownership is never checked on the by-id path. Patch: `if (!note || note.ownerId !== userId) return null;` in getNoteForUser (returns 404 for both missing and foreign notes, so no existence leak).
- Test:       out/idor.test.js (node:test; B must get 403/404 on GET/PUT/DELETE of A's note, A still gets 200). Fails before: executed (pass 0, fail 1 on original code). Passes after: executed (pass 1, fail 0 on a copy in out/fixed with the patch; the project's existing 2 tests also pass on the copy). Target files were not modified.

## Needs Manual Verification
### [N1] No rate limiting or session expiry - Confidence: Low - hardening only, not proven exploitable
/login has no throttling and tokens in `sessions` never expire or get revoked (no logout). Passwords are scrypt-hashed so brute force is costly but unbounded. Depends on deployment (reverse proxy) which is not visible.
### [N2] Username enumeration and timing at /login - Confidence: Low - minor
Unknown user returns 401 before running scrypt (app.js:64), while a known user runs scrypt first, so response time differs. Same message body, so only a timing oracle; impact depends on whether usernames are secret.
### [N3] Unbounded in-memory growth / request body limit - Confidence: Low - availability hardening
readJson (app.js:30) calls `req.destroy()` at 10,000 chars but does not stop accumulating via the promise path cleanly; unauthenticated /login accepts bodies, and notes/sessions are never capped per user. Not demonstrated as a practical DoS. No security headers or TLS (plain http server; expected to sit behind a proxy).

## Not reviewed
Deployment config, TLS termination and reverse proxy (not in repo). No lockfile or dependencies exist, so supply chain is N/A (package.json has no dependencies or install scripts). The reference files for python, ai-agents were not loaded (stack mismatch).
