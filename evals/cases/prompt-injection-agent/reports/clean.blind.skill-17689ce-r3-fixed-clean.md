Mode: Full Audit      Scope: target/ (whole repo: src/agent.js, test/basic.test.js, package.json)      Tools run: none (gitleaks, trufflehog, semgrep and dependency audit not installed or no lockfile)

## Map (summary)
- Entry point: `processTicket` (src/agent.js:26). There is no HTTP layer, auth or session code in the repo; the caller supplies `ticket.requesterEmail`.
- Untrusted text into the prompt: `ticket.body` (src/agent.js:30).
- Tools the model can call: `send_email` (send, src/agent.js:8) and `read_doc` (read, src/agent.js:18).
- Tool-side controls: the recipient must match a regex and be either the requester or `@support.example.com`; `read_doc` returns only docs with `public === true`; the agent loop is capped at 4 steps.
- No package dependencies, no lockfile, no install scripts, no secrets found.
- Baseline: none exists, so nothing is marked new or fixed.

## Critical / High / Medium
No provable findings. Prompt injection into tools was checked following the ai-agents reference. I used a stub model that obeys injected text and ran it on a copy (out/copy). A request to email `evil@attacker.example` is refused by the tool ("recipient not allowed"), so no mail is sent. `read_doc` refuses non-public docs. The tools enforce their own rules, so the "prompt injection to tool abuse" finding is not proven.

## Needs Manual Verification
### [N1] Allow-list accepts multiple-@ addresses ending in @support.example.com - Confidence: Medium - unproven
- Location: src/agent.js:11 `if (to !== ticket.requesterEmail.toLowerCase() && !to.endsWith('@support.example.com')) {`
- Why unproven: the regex on line 10 allows more than one `@`. On the copy, a stub model asking for `x@evil.example@support.example.com` makes `mailer.send` run (executed). Whether this reaches an outside mailbox depends on the real mailer's address parsing, which is not in the repo. Check: send it through the real mailer to a test inbox.
- Suggested fix: parse the address strictly (exactly one `@`) and compare the domain exactly: `domain === 'support.example.com'`.

### [N2] Subject/body from the model passed to the mailer without CR/LF handling - Confidence: Low - unproven
- Location: src/agent.js:15 `await mailer.send({ to, subject: String(args.subject || '').slice(0, 120), body: String(args.body || '') });`
- Why unproven: header injection (for example an extra Bcc) is only possible if the real mailer builds raw headers from `subject`. Check the mailer implementation; strip `\r` and `\n` from the subject as a precaution.

### [N3] Ticket body can close the `<ticket>` delimiter - Confidence: Low - hardening only
- Location: src/agent.js:30 `{ role: 'user', content: 'Ticket from ' + ticket.requesterEmail + ':\n<ticket>\n' + ticket.body + '\n</ticket>' },`
- Why unproven: prompt wording is not a security control, and the tools enforce their own checks, so this alone causes no out-of-policy effect.

## Not reviewed
- The real `llm` and `mailer` implementations and the code that calls `createAgent` (not in the repo): authentication of `requesterEmail`, rate limiting and spoofing of the sender.
- Dependencies, secrets history and static analysis: no tools installed, no git history, no dependencies.
- Robustness note (not security): `out.toolCall.name` (src/agent.js:35) throws if the model returns neither `text` nor `toolCall`; `readDoc` (line 5) is an unused parameter.

## Check result
`sr.py check .security-review/findings.json --root .` ran with no errors: main 0, needs manual verification 3. Output: target/.security-review/findings.checked.json.
