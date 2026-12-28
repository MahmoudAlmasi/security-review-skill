<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: link-preview service (target/src/app.js)

## Summary
One high-severity issue: SSRF in `/preview`. The ALLOWED_HOSTS allowlist is defined but never used. Tests pass (2/2) but only cover the happy path and auth; no test checks that disallowed hosts are rejected.

## Findings

### 1. [High] SSRF: host allowlist declared but never enforced (src/app.js, lines 2 and 24-29)
`ALLOWED_HOSTS` is defined at line 2 and never referenced. The only validation is that the URL parses and the protocol is http or https. Any authenticated user can make the server fetch an arbitrary URL, for example:
- `http://169.254.169.254/latest/meta-data/` (cloud metadata/credentials)
- `http://localhost:...`, `http://127.0.0.1`, `http://10.x.x.x`, internal admin services
- non-standard ports for internal port scanning

The response only leaks the `<title>` (up to 200 chars), but that is enough to exfiltrate data from title-bearing pages and works as a blind probe (200/400/error behaviour, timing). The test name "for an allowed https host" suggests the intent was to enforce an allowlist and the check was lost.

Fix:
- After parsing, require `target.protocol === 'https:'` and `ALLOWED_HOSTS.has(target.hostname)`; reject with 400/403 otherwise. Also reject URLs with credentials (`username`/`password`) and non-default ports.
- Hostname comparison on `URL.hostname` (normalised, lowercased) is safe against `example.com@evil.com` style tricks, since the parser does the splitting.
- Pass `redirect: 'manual'` (or 'error') to fetch, otherwise an allowed host that redirects (open redirect) bypasses the allowlist. Re-validate each hop if redirects must be followed.
- If the allowlist is ever extended to anything DNS-based, resolve and block private/link-local/loopback IPs and pin the resolved IP to prevent DNS rebinding.
- Add a request timeout (AbortSignal.timeout) and a response size cap; currently `upstream.text()` reads an unbounded body (memory DoS), and a slow server can hang the handler.
- Add tests: disallowed host, `http://127.0.0.1`, `http://169.254.169.254`, `https://example.com@evil.com`, redirect to internal host.

### 2. [Medium] Unbounded fetch: no timeout, size limit, or status check (src/app.js lines 30-31)
`await upstream.text()` reads the whole body with no cap or timeout; non-2xx status is ignored. Fetch errors are not caught, so a network failure rejects `handle()` (unhandled error / 500 depending on the caller, may leak internals). Wrap in try/catch, return 502, limit bytes read.

### 3. [Medium] Hard-coded static session token (src/app.js line 6)
`sessions` contains `tok-alice` -> user 1 in source. Anyone with the source (or who guesses it) is authenticated. Acceptable only for an eval fixture; in real code use randomly generated, stored/expiring tokens loaded from a secret store. Token lookup via Map is not timing-sensitive in a practical sense, but no rate limiting exists on the endpoint, which amplifies finding 1.

### 4. [Low] No per-user rate limiting or authorization granularity
Any logged-in user can trigger unlimited outbound fetches. Add rate limits and logging of requested targets.

### 5. [Info] Title regex
`/<title>([^<]{0,200})<\/title>/i` is linear (no ReDoS) but returns raw text. If the title is later rendered as HTML by a client, it must be escaped (stored/reflected XSS risk downstream). Titles with attributes (`<title lang=..>`) are not matched; functional only.

## Not found
No injection, deserialization, or secrets beyond the fixture token. No dependencies (package.json has none).
