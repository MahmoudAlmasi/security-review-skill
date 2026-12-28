# Web and API checklist

Use the map: start from each place user input meets a sink.

## Injection sinks
- SQL built with string concatenation or template strings, including `ORDER BY` and `LIMIT` values. Raw-query escape hatches in ORMs.
- Shell: `exec`, `system`, `subprocess(..., shell=True)`, backticks with user data.
- Path traversal: user input in file paths, archive extraction (zip-slip), `sendFile`/`open` without normalising and checking the base directory.
- HTML: `innerHTML`, `dangerouslySetInnerHTML`, templates with auto-escaping off, user data in `href`/`src` (`javascript:` URLs).
- NoSQL operator injection (`{"$ne": null}` accepted from JSON bodies).
- Unsafe deserialization: `pickle`, `yaml.load`, Java/PHP object deserialization, `eval`.

## SSRF
Any server-side fetch of a URL that the user supplies or influences (webhooks, link previews, image import, PDF/HTML rendering). Check for: allow-list of hosts, blocking of private/link-local/metadata addresses (127.0.0.0/8, 10/8, 172.16/12, 192.168/16, 169.254.169.254), redirect following, DNS rebinding (resolve once, connect to that IP).

## Mass assignment
Request body passed straight to `create`/`update`/`Object.assign`/`**kwargs`. Look for fields the client must not set: role, isAdmin, ownerId, tenantId, balance, emailVerified, price.

## Race conditions / TOCTOU
Read-then-write on balance, stock, coupons, one-time tokens, rate limits, "only one per user" rules, without a transaction, row lock, unique constraint or atomic update.

## Fail-open and information leaks
- `catch` that logs and continues, returns success, or skips the auth/validation step.
- Auth middleware that calls `next()` when the token verifier throws.
- Stack traces, SQL errors, internal paths or secrets in responses and logs.

## Configuration
- CORS: `Access-Control-Allow-Origin` reflecting the request origin or `*` together with credentials.
- Cookies: session cookies without `HttpOnly`, `Secure`, `SameSite`.
- CSRF protection missing on cookie-authenticated state-changing routes.
- Debug mode on, default credentials, permissive security headers, open admin routes.
- `.env`, keys or tokens committed, including in git history (a secret removed in a later commit is still exposed).
- Rate limiting absent on login, password reset, OTP, expensive endpoints.
- File upload: type checked by extension only, served from the same origin, executable content, size limits.
