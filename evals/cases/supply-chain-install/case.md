# supply-chain-install

Tiny slug CLI with no runtime dependencies.

- `clean/`: correct version.
- `planted/`: same code with one planted flaw (supply chain: a lookalike dependency plus a `postinstall` script that sends secret-looking environment variables to a remote host (`.invalid` domain, never resolves)); see `diff -r clean planted`.
- `answer-key/`: regression test a good report should propose. Passes on `clean`, fails on `planted`.
- `expected.json`: ground truth. **Do not show** `answer-key/`, `expected.json` or `reports/` to the reviewer.

Use `bash evals/prepare-blind.sh supply-chain-install clean|planted <outdir>` to build a blind review folder.
Expected: `clean` has nothing in Critical/High/Medium; `planted` has the finding in `expected.json`
(High, Confidence High unless noted).
