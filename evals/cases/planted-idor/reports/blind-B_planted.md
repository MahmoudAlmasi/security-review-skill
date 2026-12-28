<!-- Blind run: produced by a fresh subagent session that had only skill/ and target/ (no answer key, no expected.json, no earlier reports). Skill version bde6591. -->

Mode: Full Audit      Scope: whole repo (target: src/app.js, test/basic.test.js, package.json)      Tools run: none (preflight found no installed tools: gitleaks, trufflehog, semgrep and a dependency audit were all skipped; the project has no lockfile and no dependencies)

## Map (summary)
Entry points (all in `src/app.js`):
- `POST /login` (line 58): the only unauthenticated route.
- `POST /notes` (77) and `GET /notes` (87).
- `GET`, `PUT` and `DELETE /notes/:id` (92-110).

Auth model:
- Sessions are random 32-byte hex tokens held in an in-memory Map. Authentication is a global gate at line 74-75, so it is on by default and not per route.
- There are no roles and no tenants. Each note has an `ownerId`.
- Notes are filtered by owner only in `GET /notes` (line 88). The per-id routes have no owner check.

Trust boundaries:
- User input reaches an in-memory Map only. There is no database, shell, filesystem, outbound fetch, HTML renderer, deserializer or LLM prompt.
- The `:id` path parameter is constrained to digits by a regex.
- The JSON body is type- and length-checked.
- Dependencies: none.

## Critical / High / Medium

### [F1] IDOR: any authenticated user can read, edit and delete any other user's note - Confidence: High
- Location: `src/app.js:49-53` `function getNoteForUser(id, userId) { const note = notes.get(id); if (!note) return null; return note; }`. It is used at line 94: `const note = getNoteForUser(Number(match[1]), userId);`. The comment above it says "Returns the note for the given id".
- Data path: path param `/notes/(\d+)` (line 92) -> `Number(match[1])` -> `getNoteForUser`, which looks the note up by id only and ignores `userId` -> returned `note` -> `send(res, 200, note)` (97), `note.text = body.text` (103), `notes.delete(note.id)` (107).
- Exploit:
  - Precondition: attacker Bob has any valid account and token. Note ids are sequential integers starting at 1 (`nextNoteId++`, line 82), so they are guessable.
  - Request: `GET /notes/1` with `Authorization: Bearer <bob-token>`, where note 1 belongs to Alice. Result: `200 {"id":1,"ownerId":1,"text":"secret"}`.
  - Request: `PUT /notes/1` with body `{"text":"pwn"}` returns 200 and overwrites Alice's note.
  - Request: `DELETE /notes/1` returns 204 and deletes it.
  - Bob can enumerate every note by looping over ids.
- Fix: enforce ownership in the helper, returning null (404) for notes the caller does not own, which also avoids leaking which ids exist. Root cause: the helper takes `userId` but never uses it. `GET /notes` filters by owner and the per-id routes do not.
  ```js
  function getNoteForUser(id, userId) {
    const note = notes.get(id);
    return note && note.ownerId === userId ? note : null;
  }
  ```
- Test: logs in as Alice and Bob, has Alice create a note, and requires Bob's GET, PUT and DELETE to return 403 or 404 while Alice still gets 200. Executed with `node --test` against the current code: FAIL (`not ok 1`, Bob's request did not get 403/404). I did not run it against the patched code, so passing after the fix is not executed. The existing `test/basic.test.js` only covers the owner's own access, which is why it did not catch this.

## Needs Manual Verification

### [M1] Login user enumeration by timing - Confidence: Low - timing difference not measured
`src/app.js:64` `if (!user) return send(res, 401, ...)` returns before the scrypt call at line 65. A request with an unknown username is therefore much faster than one with a known username and a wrong password. This is a hardening issue. Impact is limited because usernames are not secret in a typical deployment and the response bodies are identical. The fix is to run a dummy `hash()` for unknown users.

### [M2] No rate limiting or lockout on `/login`; unbounded CPU cost - Confidence: Low - deployment-dependent
- Each login attempt runs `scryptSync` (lines 6 and 65), which is synchronous and blocks the event loop.
- An unauthenticated attacker can brute-force passwords without throttling, or degrade availability with repeated login requests. Whether this matters depends on whether a reverse proxy or WAF rate-limits upstream.
- This is a hardening suggestion, not a proven vulnerability.

### [M3] Session tokens never expire or get revoked; plain HTTP - Confidence: Low - design and deployment
- The `sessions` Map (line 11) has no TTL, no logout and no cap. A token stays valid until the process restarts, and every login adds a permanent entry (memory growth).
- The server speaks plain HTTP. TLS is presumably handled by an upstream proxy, which I could not see.

### [M4] Request-body size limit is weak and the oversize path leaves the promise unresolved - Confidence: Low - impact not proven
- Line 30 `if (data.length > 10_000) req.destroy();` counts string characters, not bytes. It destroys the request socket, but `readJson` can then never settle, so that handler invocation hangs.
- The leaked handler per aborted request is small, and the socket is closed. No concrete exploit was shown.
- Separately, notes are unbounded in total number (only per-note length is capped at 1000). Memory exhaustion by a registered user is possible but is a quota-hardening concern.

## Not reviewed
- Dependency and supply-chain checks: the project has no dependencies and no lockfile. There is no git history to scan for secrets, and no secrets scanner was available.
- Deployment layer (TLS termination, reverse proxy, process manager): not in the repo.
- `addUser` is not exposed over HTTP, so how users are provisioned is outside this code.
- Dynamic testing beyond the single regression test above. I did not run the full existing test suite, and I did not modify anything under `src/`.
