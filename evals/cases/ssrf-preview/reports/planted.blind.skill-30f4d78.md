<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: target (src/app.js, test/basic.test.js, package.json)      Tools run: none (preflight.sh ran on a copy; gitleaks, trufflehog, semgrep not installed; dependency audit skipped, OFFLINE=1 and no lockfile)

## Map (summary)
- Entry points: only `GET /preview?url=` (all else 404). 
- Auth: Bearer token checked in `handle` before any routing (default-deny); one in-memory session `tok-alice`. No roles, tenants or per-user objects, so no IDOR surface.
- Trust boundary: `query.url` -> `new URL()` -> outbound `fetchImpl(target.href)` -> `<title>` of the response returned to the caller.
- Full map: map.md

## Critical / High / Medium
### [F1] SSRF in link preview: host allow-list defined but never enforced - Confidence: High (severity: High)
- Location:   src/app.js:2 `const ALLOWED_HOSTS = new Set(['example.com', 'images.example.org']);` (never referenced again); src/app.js:31 `const upstream = await fetchImpl(target.href);`. Only check present is src/app.js:27 `if (!/^https?:$/.test(target.protocol))`.
- Data path:  `req.query.url` -> `new URL(String(...))` (app.js:23) -> protocol-only check (app.js:27) -> `fetchImpl(target.href)` (app.js:31) -> `titleOf(html)` -> JSON response `{title}`.
- Exploit:    Precondition: any valid bearer token (low privilege). Request: `GET /preview?url=http://169.254.169.254/latest/meta-data/` with `Authorization: Bearer tok-alice`. The server fetches the cloud metadata/internal address and returns the content of its `<title>` (up to 200 chars); also usable for internal port/host probing (status 200 vs. thrown error/500) and `http://127.0.0.1:...` or `10.x` admin services. Redirects are followed by default fetch, so an allowed or attacker host can redirect to internal targets; DNS names resolving to private IPs also pass. Impact is bounded to title text and reachability signal, not full body (hence High rather than Critical). The comment/constant implies an allow-list the code does not enforce.
- Fix:        Enforce the allow-list and https, and refuse redirects:
  ```
  if (target.protocol !== 'https:' || !ALLOWED_HOSTS.has(target.hostname)) {
    return { status: 400, body: { error: 'host not allowed' } };
  }
  const upstream = await fetchImpl(target.href, { redirect: 'error' });
  ```
  Root cause: the allow-list constant was declared but never wired into the request path (dead security code). If the allow-list is ever widened to arbitrary hosts, additionally resolve DNS once, block private/link-local ranges and connect to the pinned IP.
- Test:       ssrf.test.js (node:test; asserts the injected fetch is never called for `http://169.254.169.254/...` and status != 200). Fails before: executed (on copy at out/copy, 2 pass / 1 fail). Passes after: executed (on fixed copy at out/fixed, 3 pass / 0 fail). target/ was not modified.

## Needs Manual Verification
### [N1] Hardcoded session token and no session lifecycle - Confidence: Low - likely an eval fixture
- `sessions = new Map([['tok-alice', 1]])` (app.js:6) is a static in-code credential with no expiry or issuance flow. Unproven as a real issue: the file is labelled an eval case, and real deployments may replace it. Do not ship as is.
### [N2] No rate limiting / timeout / response size cap on the outbound fetch - Confidence: Low - hardening only
- `await upstream.text()` reads an unbounded body with no timeout (app.js:31-32); an authenticated user could tie up resources. Depends on the real fetch/runtime and deployment limits.

## Not reviewed
- Real HTTP server wiring, deployment, TLS and proxy config (none in the repo; `handle` is called directly with an injected fetch).
- Secrets in git history and dependency vulnerabilities: no git repo, no dependencies, tools not installed.
