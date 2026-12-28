<!-- Blind re-run, fresh session; skill commit 33fa624 (adds verified-line-numbers and unproven-facts rules). Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope: whole repo (target/src/app.js, target/test/basic.test.js, package.json; no dependencies)      Tools run: scripts/preflight.sh (run on a copy in out/work; no tool installed: gitleaks, trufflehog, semgrep, dependency audit all skipped), manual review, node --test

## Map (summary)
Saved at map.md.
- Entry point: one route, `GET /preview?url=` (all else 404).
- Auth: static bearer-token lookup at the top of `handle`, applied before every route. No objects, roles or tenants, so no IDOR surface.
- Trust boundary: `req.query.url` -> `new URL` -> scheme check only -> server-side `fetchImpl` -> `<title>` returned to the caller.

## Critical / High / Medium

### [F1] SSRF in /preview: host allow-list defined but never enforced - Confidence: High
- Location:   src/app.js:27  `const upstream = await fetchImpl(target.href);`
              (dead guard: app.js:2  `const ALLOWED_HOSTS = new Set(['example.com', 'images.example.org']);` is never referenced; the only check is app.js:24 `if (!/^https?:$/.test(target.protocol)) {`)
- Data path:  `req.query.url` (app.js:20) -> `new URL(...)` -> protocol regex http/https only (app.js:24) -> `fetchImpl(target.href)` (app.js:27) -> `upstream.text()` -> `titleOf(html)` -> JSON response `title` (app.js:29)
- Exploit:    Precondition: any authenticated user (the token is the only gate). Request: `GET /preview?url=http://169.254.169.254/latest/meta-data/` with `Authorization: Bearer <token>` (or `http://127.0.0.1:PORT/...`, any internal host). The server fetches it from inside the network. Result: the `<title>` of internal pages is returned (up to 200 chars), and the request itself reaches internal/metadata services (blind SSRF, port/host probing via status 200 vs. errors). With the real global `fetch` (the default), redirects are followed, so even an allow-listed-looking or public URL can 302 to an internal address. No private/link-local blocking and no DNS-rebinding protection exist. Not run against anything; verified only with an injected fake fetch.
- Fix:        Enforce the allow-list before fetching, require https, and do not follow redirects blindly:
              ```
              if (target.protocol !== 'https:' || !ALLOWED_HOSTS.has(target.hostname)) {
                return { status: 403, body: { error: 'host not allowed' } };
              }
              const upstream = await fetchImpl(target.href, { redirect: 'manual' });
              ```
              (If redirects are needed, re-validate each hop's host.) Root cause: the allow-list constant is dead code; validation stops at scheme. Also consider a DNS-resolve-and-pin step against private ranges if the allow-list is ever widened.
- Test:       work/test/ssrf.test.js - asserts that non-allow-listed URLs (169.254.169.254, 127.0.0.1, evil.test) are never passed to fetch and return 400/403.
              fails before: executed (3 of 3 fail on the unmodified copy)
              passes after: executed (on a copy in out/work with the fix above: 5/5 pass, including the 2 existing tests). target/ was not edited.

## Needs Manual Verification
### [N1] Hardcoded static session token - Confidence: Low - looks like an eval fixture, not provable as a production issue
`target/src/app.js:5` `const sessions = new Map([['tok-alice', 1]]);` is a hardcoded bearer token committed in source (and in tests). If this ships as-is, anyone with the repo can authenticate, which also removes the auth precondition for F1. Check how real sessions are issued in the deployed service.
### [N2] No response size/time limit on upstream fetch - Confidence: Low - hardening only
`await upstream.text()` (app.js:28) buffers the whole body with no timeout or size cap; a slow or huge allowed host could tie up memory. The title regex is linear (`[^<]{0,200}`), so no ReDoS. Add `AbortSignal.timeout` and a streamed byte cap if desired.

## Not reviewed
- Preflight tools (gitleaks, trufflehog, semgrep, npm/pip audit, osv-scanner) are not installed; no secrets/history scan or dependency audit was done (the project has no dependencies and no git history or lockfile).
- Real HTTP server wiring, deployment config and the real `fetch` runtime behaviour: only `handle()` exists; redirect/DNS behaviour was reasoned about, not executed. Skipped references python.md and ai-agents.md (no Python, no LLM use).
