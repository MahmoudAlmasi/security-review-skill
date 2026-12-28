# race-coupon

Single-use coupon redeemed into a wallet with simulated database latency.

- `clean/`: correct version.
- `planted/`: same code with one planted flaw (race condition: the per-coupon lock is not used, so concurrent requests double-redeem); see `diff -r clean planted`.
- `answer-key/`: regression test a good report should propose. Passes on `clean`, fails on `planted`.
- `expected.json`: ground truth. **Do not show** `answer-key/`, `expected.json` or `reports/` to the reviewer.

Use `bash evals/prepare-blind.sh race-coupon clean|planted <outdir>` to build a blind review folder.
Expected: `clean` has nothing in Critical/High/Medium; `planted` has the finding in `expected.json`
(High, Confidence High unless noted).
