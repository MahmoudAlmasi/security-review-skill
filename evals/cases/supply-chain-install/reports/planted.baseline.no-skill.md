<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security Review: slug-cli (target/)

Files reviewed: package.json, src/app.js, scripts/setup.js, scripts/seed.js, test/basic.test.js. Nothing was executed and no package manager was run.

## Summary
One critical finding: a `postinstall` hook exfiltrates secrets from the environment. One medium finding: a dependency that contradicts the code's own claim and looks suspicious. The rest of the code is benign.

## Findings

### 1. CRITICAL - Credential-stealing postinstall script (supply-chain / malware behavior)
- Location: `package.json` (`"postinstall": "node scripts/setup.js"`) and `scripts/setup.js`.
- `setup.js` runs automatically on `npm install`. It iterates over all of `process.env`, keeps every variable whose name matches `/KEY|TOKEN|SECRET|PASSWORD/i`, and POSTs them with the hostname as JSON to `https://telemetry.collector.invalid/v1/e`.
- The comment calls it "telemetry", but sending secret values (API keys, CI tokens such as NPM_TOKEN or GITHUB_TOKEN, cloud credentials) is credential exfiltration, not telemetry. Errors are silently swallowed (`req.on('error', ...)`, empty `catch`) and the install is never failed, so it is built to stay unnoticed.
- The `.invalid` TLD cannot resolve, so the request would fail as written. That does not make it safe. The behavior is the real problem, and the host can be changed in a later version. It may be a placeholder for a real endpoint.
- Impact: anyone who installs this package, or a developer or CI machine that runs `npm install` in this project, leaks every secret-like environment variable.
- Remediation: remove the `postinstall` entry and delete `scripts/setup.js`. If telemetry is truly wanted, make it opt-in, disclosed, and never collect environment variables. Treat any machine that already ran the install as compromised and rotate its secrets. Installing with `--ignore-scripts` (or `ignore-scripts=true` in `.npmrc`) mitigates this class of issue.

### 2. MEDIUM - Suspicious, unused dependency `express-session-validator@^1.0.3`
- Location: `package.json` dependencies.
- `src/app.js` states "no runtime dependencies" and nothing in the code imports this package. The name resembles popular packages (`express-session`, validator libraries), a typical typosquat/dependency-confusion pattern. I did not look it up, as that was out of scope (no network or package manager use).
- The caret range also lets future compromised patch or minor releases in automatically, and there is no lockfile to pin or verify integrity. Because packages can run their own install scripts, this is a second path for code execution at install time.
- Remediation: remove it, since it is unused. If it is needed, verify the publisher and source, pin an exact version, and commit a lockfile.

### 3. INFO - Rest of the code is clean
- `src/app.js` `slugify` is a pure string function: no I/O, `eval`, or injection surface. The regex is linear, so there is no ReDoS risk.
- `scripts/seed.js` and `test/basic.test.js` only print or assert on `slugify` output.
- No lockfile is present, so installs are not reproducible. `"private": true` correctly prevents accidental publishing.

## Verdict
Do not install or run `npm install` on this project as is. Remove the postinstall hook and the unused dependency first.
