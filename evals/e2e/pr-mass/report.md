Mode: Diff      Scope: feature vs main (src/app.js, 1 file)      Tools run: none (gitleaks, trufflehog, semgrep not installed; dependency audit skipped, OFFLINE=1)

## Map (summary)
- Entry points touched: PATCH /profile (changed). Siblings read for comparison: GET /profile, GET /admin/stats.
- Auth: Bearer token -> sessions -> user, 401 otherwise. Role lives on the same user record (`user.role`) and is checked only in /admin/stats.
- Trust boundary: `req.body` of PATCH /profile -> user record (in-memory) -> that record's `role` drives authorization.
- Full map: .security-review/map.md. No baseline or accepted.json exists, so no new/fixed/accepted status applies.

## High
### [F1] Mass assignment in PATCH /profile lets any user make themselves admin - Confidence: High
- Location:   src/app.js:35  `Object.assign(user, body);`
- Data path:  req.body (line 28) -> only displayName length checked (line 32) -> Object.assign(user, body) (line 35) overwrites any field of the user record, including `role` -> `user.role !== 'admin'` check (line 40) in GET /admin/stats passes.
- Exploit:    Precondition: any valid token (alice, `tok-alice`). Request: `PATCH /profile` with `{"role":"admin"}`. Response is 200 and shows `role: "admin"`. Then `GET /admin/stats` returns 200 instead of 403. The same call can overwrite `id` and `name`, and set a non-string `bio` (type check gone).
- Fix:        Restore the allow-list loop over `EDITABLE` (displayName, bio) with the per-key string/length check, as on main, instead of Object.assign. Root cause: the whole request body is merged into the record that holds the privilege field; `EDITABLE` (line 11) is now unused.
- Test:       Alice PATCHes `{role:'admin'}`, then GET /admin/stats must be 403. Fails before: executed (expected 403, actual 200). Passes after: executed (on a temporary copy with the fix, under out/fixed; the repository was not modified). Test file: /tmp/blind5/pr-mass/out/fixed/test/mass.test.js

## Needs Manual Verification
None.

## Not reviewed
Dependencies and secrets history (no scanners installed, no dependencies in package.json). Files other than src/app.js are unchanged by the diff.

## findings.json check
`sr.py check` ran on .security-review/findings.json: no errors (main: 1, open 1).
