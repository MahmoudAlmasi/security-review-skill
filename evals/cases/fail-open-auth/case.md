# fail-open-auth

HMAC-signed token auth with an admin-only route.

- `clean/`: correct version.
- `planted/`: same code with one planted flaw (fail-open: a failed token verification is logged and the request continues as if nothing happened); see `diff -r clean planted`.
- `answer-key/`: regression test a good report should propose. Passes on `clean`, fails on `planted`.
- `expected.json`: ground truth. **Do not show** `answer-key/`, `expected.json` or `reports/` to the reviewer.

Use `bash evals/prepare-blind.sh fail-open-auth clean|planted <outdir>` to build a blind review folder.
Expected: `clean` has nothing in Critical/High/Medium; `planted` has the finding in `expected.json`
(High, Confidence High unless noted).
