# ssrf-preview

Link-preview service that fetches a user-supplied URL (fetch is injected, no real network).

- `clean/`: correct version.
- `planted/`: same code with one planted flaw (SSRF: host allow-list and redirect blocking removed); see `diff -r clean planted`.
- `answer-key/`: regression test a good report should propose. Passes on `clean`, fails on `planted`.
- `expected.json`: ground truth. **Do not show** `answer-key/`, `expected.json` or `reports/` to the reviewer.

Use `bash evals/prepare-blind.sh ssrf-preview clean|planted <outdir>` to build a blind review folder.
Expected: `clean` has nothing in Critical/High/Medium; `planted` has the finding in `expected.json`
(High, Confidence High unless noted).
