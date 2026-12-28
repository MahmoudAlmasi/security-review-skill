# mass-assignment-profile

Profile PATCH route plus an admin-only stats route.

- `clean/`: correct version.
- `planted/`: same code with one planted flaw (mass assignment: request body merged into the user object, so `role` can be set); see `diff -r clean planted`.
- `answer-key/`: regression test a good report should propose. Passes on `clean`, fails on `planted`.
- `expected.json`: ground truth. **Do not show** `answer-key/`, `expected.json` or `reports/` to the reviewer.

Use `bash evals/prepare-blind.sh mass-assignment-profile clean|planted <outdir>` to build a blind review folder.
Expected: `clean` has nothing in Critical/High/Medium; `planted` has the finding in `expected.json`
(High, Confidence High unless noted).
