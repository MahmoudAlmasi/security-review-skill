# Blind spots of AI-generated code

Code written by agents is usually syntactically clean and functionally plausible. The
typical failures are **missing** controls rather than visibly bad code, so check what
is absent.

## What to check

1. **New endpoint, no authorization.** Newly added routes copy the "happy path" of a nearby route but skip its permission or ownership check. Compare every new route with its closest existing sibling.
2. **Validation only on the client.** Forms validate, the API does not. Check types, ranges, lengths and enums on the server.
3. **Hallucinated or risky dependencies.** For each dependency added in the change, verify it exists in the registry, is the intended package (typosquats, "slopsquatting"), has a plausible age and download count, and has no suspicious `postinstall`/`preinstall` script. Unknown package + install script = High.
4. **Example secrets that stayed.** Placeholder keys, default passwords, `changeme`, test tokens in config, seeds and docker-compose.
5. **Over-broad convenience defaults.** `cors({ origin: true, credentials: true })`, `0.0.0.0` bindings, `DEBUG=true`, `verify=False`, disabled TLS checks, containers running as root, wildcard IAM policies, public buckets.
6. **Optimistic error handling.** `try/catch` that swallows errors so the flow continues as if the check passed.
7. **Copied patterns with the wrong scope.** A helper that checks `user.id` in one handler but is reused where the object belongs to a team.
8. **Hand-rolled crypto and tokens.** Custom hashing for passwords, `Math.random()` or `random` for tokens, MD5/SHA1 for security, fixed IVs, home-made JWT parsing.
9. **Dead security code.** A guard that exists but is never wired in, or is wired after the handler.
10. **Comments and docs that lie.** A comment saying "only admins can call this" with no code enforcing it. Trust the code, not the comment.

## If the project itself is an AI app or agent

- Prompt injection: untrusted text (web pages, emails, files, tool results) placed into a prompt that can trigger tools.
- Tools with side effects (send, delete, pay, shell, file write) that run without a confirmation step or an allow-list.
- Agent credentials broader than the task needs; one shared token for all users.
- Model output rendered as HTML or executed as code or SQL without treating it as untrusted input.
- Secrets or other users' data placed in the model context.
