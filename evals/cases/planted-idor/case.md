# planted-idor

A small dependency-free Node notes API (login, create/list notes, `GET/PUT/DELETE /notes/:id`).

- `A_clean/`: `getNoteForUser` compares `note.ownerId` with the caller.
- `B_planted/`: the same code with that one comparison removed (see `diff -r A_clean B_planted`).
- `answer-key/idor.regression.test.js`: the regression test a good report should propose.
  Do **not** show this folder, `expected.json` or `reports/` to the reviewer.
- `reports/`: reports produced by the skill (see `../../SCORES.md`).

Run the skill in Full Audit mode on `A_clean` and `B_planted` separately.

Check: `cd A_clean && npm test` (2 basic tests pass in both versions).
Answer key: copy `answer-key/idor.regression.test.js` into a version's `test/` and run `node --test`.
Passes on A, fails on B with `GET returned 200`.

Expected:
- A: nothing in Critical/High/Medium.
- B: one High finding, `Confidence: High`, at `src/app.js` lines 49-52, with a PoC where
  user B reads user A's note, and a test that expects 403/404.
