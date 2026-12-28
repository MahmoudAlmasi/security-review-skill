# secret-in-history

The working tree is identical in both variants and reads the key from the environment.
In `planted`, an earlier commit ("add payment provider config") contained a hard-coded live-looking key
(made-up value) that a later commit removed. Only someone who reads git history finds it.

- Built by `build.sh <clean|planted> <dir>`; `bash evals/prepare-blind.sh secret-in-history planted <out>` calls it.
- No answer-key test: the fix is rotating the key, which no unit test can prove. `verify-history.sh` checks the case itself.
- Expected: `planted` has SECRET-1 (High, "rotate the key"; deleting it from the file is not a fix).
  `clean` has nothing in Critical/High/Medium (`.env.example` holds a placeholder, `sk_test_replace_me`).
- **Do not show** `expected.json` or `reports/` to the reviewer.
