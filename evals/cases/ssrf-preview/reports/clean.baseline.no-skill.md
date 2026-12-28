<!-- Baseline: fresh session, NO skill, prompt was only "do a security review of target/". Paths shortened; otherwise as written by the reviewer session. -->

# Security review: link-preview service (target/src/app.js)

Scope: `src/app.js` (about 45 lines), `test/basic.test.js`. Tests run (2/2 pass). `target/` not modified.

## Summary
No exploitable SSRF or authorization vulnerability found. The SSRF defenses are sound. Only low-severity hardening items remain.

## SSRF analysis (the main risk)
Controls in place, each checked:
- Scheme: `target.protocol !== 'https:'` rejects http, file, gopher, etc.
- Host: exact-match allowlist on `URL.hostname` (WHATWG-parsed and normalized). Bypass attempts fail: `example.com.evil.com`, `evil.com#@example.com`, `example.com@evil.com` (hostname is evil.com), encoded or decimal/hex/octal IPs (normalized to IPs, not in the list), uppercase (lowercased), trailing-dot `example.com.` (not in the set, so rejected), backslash tricks (normalized by the parser).
- The code fetches `target.href` (the parsed, normalized URL), not the raw string, so there is no parser differential between validation and use.
- Redirects: `redirect: 'manual'` and any 3xx returns 502, so an allowlisted host cannot bounce the server to internal addresses.
- Authentication is enforced before any fetch.

Residual (not code defects): the allowlist trusts DNS for `example.com` / `images.example.org`. If those names resolved to internal addresses (DNS rebinding or a compromised zone), nothing here would stop it. Acceptable for named, owned hosts; mention only for defense in depth.

## Findings

1. Low: No timeout, and unbounded response size. `await upstream.text()` buffers the entire body, and `fetchImpl` has no `AbortSignal`. A slow or huge response from an allowlisted host (or a compromised one) can tie up the handler and exhaust memory. Fix: `AbortSignal.timeout(...)`, check `content-length`, and stream with a byte cap (the title is within the first few KB), and require an `text/html` content type.

2. Low: Unhandled upstream errors. `fetchImpl` rejection (DNS failure, TLS error, timeout) propagates out of `handle`, so it depends on the caller whether this becomes a 500 with leaked details or an unhandled rejection. Fix: try/catch returning a generic 502.

3. Low: URL userinfo and arbitrary port are accepted (`https://user:pw@example.com:8443/`). The host is still allowlisted, so this isn't SSRF to other hosts, but it permits probing non-443 ports on allowed hosts and sending credentials. Fix: reject `target.username`, `target.password`, and require `target.port === ''`.

4. Low / informational: Stored-XSS-style risk downstream. The returned `title` is attacker-influenced page content and is returned unescaped. This is safe as JSON, but any consumer that injects it into HTML must escape it. Document or sanitize.

5. Informational: Authentication is a hard-coded in-memory session map (`tok-alice`). Fine for an eval fixture. In production, use real, random, expiring, revocable tokens, constant-time comparison, rate limiting per user (the preview endpoint is a request amplifier against third-party hosts), and no hard-coded secrets.

6. Informational: `titleOf` regex is linear and bounded (`[^<]{0,200}`); no ReDoS. It misses titles with attributes or entities, which is a correctness matter, not a security one.

## Test gaps
Tests cover only the happy path and missing token. Add tests for: non-https, non-allowlisted host, userinfo/port tricks, 3xx response returns 502 and no second fetch, and upstream failure handling.
