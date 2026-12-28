<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Diff      Scope: `feature` vs `main` (1 commit, src/app.js, +6/-2), plus the rest of src/app.js and test/basic.test.js      Tools run: preflight.sh (none installed: gitleaks, trufflehog, semgrep absent; dependency audit skipped with OFFLINE=1, and there is no lockfile or dependencies anyway); `node --test` on a copy in out/ (2/2 pass)

## Map (summary)
- Entry points touched by the diff: `POST /notes` and `PUT /notes/:id`. Both now call the new helper `validText(body)`.
- Auth and access model: `POST /login` is the only open route. All other routes sit behind `authenticate(req)` (Bearer token looked up in the `sessions` map, which gives 401 when missing). This is unchanged by the diff. Per-object access goes through `getNoteForUser(id, userId)`, which returns null (404) unless `note.ownerId === userId`. `PUT` and `DELETE` on `/notes/:id` run after that check, as does `GET`. `GET /notes` filters by `ownerId`. All unchanged.
- Trust boundary: JSON body `text` goes through `validText` (string, length 1..1000), then is stored in `note.text` and returned as JSON. No SQL, shell, filesystem, HTML or outbound fetch sink is involved.
- Sibling comparison: no new routes were added. The diff only swaps two inline validation checks for a shared helper.

## Critical / High / Medium
No provable findings.

The change is a refactor of input validation into `validText`, and it tightens it. Empty strings are now rejected with 400. Both call sites still validate before any write. `validText` returns `body` itself when `body` is null (falsy), and the callers treat that as invalid, so there is no fail-open. The auth and ownership checks are untouched and still run first.

## Needs Manual Verification
None. Two non-security notes, not findings:
- Behavior change: `text: ""` was previously accepted and is now rejected with 400 on POST and PUT. This is a functional change that clients may notice, and the existing tests do not cover it.
- `validText` can return a non-boolean (`null` or an object). This is harmless because callers only use it in a boolean context.

## Not reviewed
- No dependencies exist (package.json has no dependencies), so supply-chain review was not applicable.
- Pre-existing code outside the diff was only read for context, not audited in full. Items seen there that are out of scope, not caused by this PR, and not proven exploitable: no rate limiting on `/login`, and sessions never expire. Neither is reported as a finding.
- Preflight tools were unavailable, so there was no automated secrets scan or static analysis. I read the diff and the changed file in full and found no secrets.
- Regression tests: none proposed, because there are no High or Critical findings.
