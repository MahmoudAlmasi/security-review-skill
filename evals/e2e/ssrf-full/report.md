Mode: Full Audit      Scope: whole repo (src/app.js, test/basic.test.js)      Tools run: none (preflight: gitleaks, trufflehog, semgrep, dependency audit all unavailable or no lockfile)

## Map (summary)
- Entry points: `GET /preview?url=` (src/app.js:17); everything else returns 404.
- Auth: static bearer-token map (`sessions`, line 5), checked for every request at line 15. Single user, no roles or tenants, so no IDOR surface.
- Trust boundary: `req.query.url` -> `new URL` -> outbound `fetchImpl` (line 27) -> `<title>` returned. Full map in `.security-review/map.md`.
- Baseline: none exists, so nothing is marked new or fixed.

## High
### [F1] SSRF in /preview: allow-list defined but never enforced - Confidence: High
- Location:   src/app.js:27  `const upstream = await fetchImpl(target.href);`
- Data path:  `req.query.url` (line 20) -> `new URL` (20) -> only the http/https scheme is checked (24) -> `fetchImpl(target.href)` (27) -> title extracted (29) and returned. `ALLOWED_HOSTS` (line 2) is never referenced anywhere.
- Exploit:    Precondition: any valid token. `GET /preview?url=http://169.254.169.254/latest/meta-data/` with `Authorization: Bearer tok-alice` makes the server request the metadata endpoint. The same works for `http://127.0.0.1:PORT/` or internal 10.x hosts. The response is 200 with the page's `<title>`. Only the title comes back, so this is mostly a blind internal request or port scan, plus data leakage when the target has a title. Default `fetch` also follows redirects.
- Fix:        Reject unless `target.protocol === 'https:'` and `ALLOWED_HOSTS.has(target.hostname)`, and call `fetchImpl(target.href, { redirect: 'error' })`. Root cause: the allow-list constant is dead code. If arbitrary hosts are ever required, resolve DNS and block private and link-local ranges, then connect to that IP.
- Test:       `/tmp/blind5/ssrf/out/ssrf.test.js` requests 169.254.169.254, 127.0.0.1 and evil.test; none may return 200 and fetch must not be called. Fails before: executed. Passes after: executed (fix applied on the copy `/tmp/blind5/ssrf/out/after`; target untouched).

## Needs Manual Verification
### [N1] Redirects and DNS rebinding even with an allow-list - Confidence: Medium - depends on external hosts
Default `fetch` follows redirects. Whether an allow-listed host has an open redirect or rebindable DNS cannot be seen in this repo. Re-check after applying F1 (the `redirect: 'error'` option covers redirects).

### [N2] Hardcoded static token, no timeout or body-size cap on upstream fetch - Confidence: Low - hardening only
`src/app.js:5` `const sessions = new Map([['tok-alice', 1]]);` looks like a fixture, and real token provisioning is outside the repo. `upstream.text()` (line 28) has no timeout or size limit. Neither is proven exploitable.

## Not reviewed
Real network behavior (fetch is injected in tests), deployment config, and dependencies (there are none and no lockfile).

## findings.json check
`sr.py check` ran on `.security-review/findings.json` with no errors: main 1 (open 1), needs manual verification 2.
