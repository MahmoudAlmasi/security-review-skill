<!-- Blind run, fresh session with skill/ and target/ only; skill commit 30f4d78. Paths shortened; otherwise as written by the reviewer session. -->

Mode: Full Audit      Scope:  (src/app.js, test/basic.test.js, package.json)      Tools run: none (preflight ran on a copy; gitleaks, trufflehog, semgrep not installed; dependency audit skipped as OFFLINE=1 and there is no lockfile). Existing tests: 2/2 pass. Extra URL-parsing probes run on a copy in out/tcopy.

## Map (summary)
- Entry points: one route, GET /preview?url=. Anything else returns 404.
- Auth: Bearer token checked against an in-memory Map at the top of handle(), before routing. Every route is covered (default-deny). There are no per-object resources or tenants, so IDOR does not apply.
- Trust boundary: query.url -> new URL() -> https-only plus exact-hostname allow-list (example.com, images.example.org) -> fetchImpl(target.href, {redirect:'manual'}) -> title regex -> JSON. This is the only sink (outbound fetch).

## Critical / High / Medium
No provable findings.

SSRF controls verified in the code:
- Scheme must be https:, and the hostname must be an exact member of ALLOWED_HOSTS. The check runs on the parsed URL, and the fetch uses the same parsed object's `target.href`, so there is no parser mismatch between check and use.
- Probes (executed on a copy) all gave the expected result:
  - `https://example.com@127.0.0.1/`, `https://127.0.0.1/`, `https://example.com.evil.com/`, `https://example.com./` and `http://example.com/` were all rejected with 400.
  - `https://exam%70le.com/` and `https://example.com\@evil.com/` returned 200, but the fetched URLs were `https://example.com/` and `https://example.com/@evil.com/`. The host is example.com in both cases, so these are not bypasses.
- Redirects are not followed (`redirect:'manual'`, 3xx returns 502), which closes the usual allow-list bypass through an open redirect on an allowed host.
- DNS rebinding and private-IP blocking are not needed here. Only fixed public hostnames are reachable, and the attacker does not control their DNS. This holds as long as the allow-list stays limited to hosts the operator controls.
- Auth is checked before the fetch, so unauthenticated users cannot trigger outbound requests.

## Needs Manual Verification
### [N1] Hard-coded session token `tok-alice` - Confidence: Low - unproven: this is an eval fixture and the real session source is not visible
- Location: src/app.js:6 `const sessions = new Map([['tok-alice', 1]]);`
- A static bearer token in source would be a full authentication bypass if this shipped to production. The file header says it is an eval case, and the token is used by the tests. Confirm that real deployments load sessions from a proper store.

### [N2] Unbounded upstream read and no timeout - Confidence: Low - hardening only, not exploitable against attacker-chosen hosts
- Location: src/app.js:32 `const html = await upstream.text();`
- The whole response body is read with no size cap or timeout. Only allow-listed hosts can be fetched, so an attacker cannot point it at a slow or huge server. Impact is limited to a compromised or misbehaving allowed host, or to repeated requests tying up memory. There is also no rate limit per user. Consider a body-size cap, an `AbortSignal.timeout`, and rate limiting.

### [N3] Non-default port accepted - Confidence: Low - hardening only
- Location: src/app.js:25 `!ALLOWED_HOSTS.has(target.hostname)`
- `hostname` ignores the port, so `https://example.com:8443/x` is fetched (probe confirmed). This only reaches other ports on the allowed hosts, which the operator controls. If those hosts run other services on other ports, pin `target.port === ''`.

## Not reviewed
- The real HTTP layer, the real `fetch` implementation (injected in this case), deployment and network egress configuration, and the production session store. None exist in the target.
- Dependencies: package.json has none, and there is no lockfile.
- Git history and secrets scanning: the target is not a git repo and no scanner is installed. A manual grep found only the `tok-alice` fixture.
- Regression tests: none proposed, since there are no High or Critical findings.
