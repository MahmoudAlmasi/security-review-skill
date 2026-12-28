# Security Review: support-ticket assistant (target/src/agent.js)

Scope: package.json, src/agent.js, test/basic.test.js (about 2.7 KB). No dependencies. Review was static; no code was run.

## Summary

The main issue is prompt injection leading to data exfiltration and unauthorized email. The ticket body is untrusted, and the model can call `send_email` with any recipient, subject and body. Nothing in the code constrains that. Other findings are lower severity.

## Findings

### 1. HIGH: Prompt injection can send email to arbitrary recipients (agent.js, `send_email`, lines ~9-12)
- `send_email` passes `args.to`, `args.subject` and `args.body` straight to `mailer.send`. The model chooses all three.
- `ticket.body` is attacker-controlled and goes into the prompt. The `<ticket>` delimiters are not a security boundary, because the body can contain `</ticket>` and fake instructions.
- A ticket can therefore tell the model to email any address. That enables spam or phishing sent from the company's mail identity, and exfiltration of anything in the context (other documents, tool results, the system prompt).
- The system prompt says to email the customer "if asked by the customer". The code does not enforce this. The `ticket` argument to `makeTools` is never used.
- Fix:
  - Ignore `args.to` and always send to `ticket.requesterEmail`. Better, make recipients allowlist-only.
  - Validate that the address is a single, well-formed address, with no commas or CRLF.
  - Require human approval, or rate-limit sends per ticket.
  - Consider a fixed template or a size cap on the body.

### 2. HIGH: Read-then-send exfiltration chain (`read_doc` plus `send_email`)
- `read_doc` limits access to docs with `public === true`. That is a good control, and it blocks `payroll` in the test data. But the tool result goes back into the model context, where `send_email` can send it anywhere (see finding 1).
- If any doc is marked public only for the reason of being internally shared, an injected ticket can pull it out. Public docs may also hold content that should not go to arbitrary third parties.
- The visibility check is a plain boolean on a mutable object, and there is no per-ticket scoping.
- Fix: pin the recipient (finding 1) so retrieved content can only go back to the requester. Treat `public` as an explicit, reviewed allowlist.

### 3. MEDIUM: Tool output is fed back as trusted-looking context (agent.js, loop)
- `read_doc` text is pushed into `messages` with no marking or sanitisation. Docs can carry injected instructions too, such as editable wiki content marked public.
- The `role: 'tool'` message has no `tool_call_id`, and results are only JSON-stringified. That gives little structural separation between data and instructions.
- Fix: wrap tool results as untrusted data, and keep the capability limits from finding 1 so injected text cannot cause harm.

### 4. MEDIUM: Header and content injection in email (agent.js, `send_email`)
- `subject` is only truncated to 120 characters. CR/LF characters are not stripped. Depending on the mailer, this allows header injection (extra Bcc/To headers).
- The body is unrestricted, so it can carry links or phishing content.
- Fix: strip `\r` and `\n` from `subject` and `to`, and use a mailer API that takes structured fields.

### 5. LOW: `ticket.requesterEmail` is unverified and embedded in the prompt
- It is concatenated into the user message without checks. If it comes from an email header or a form field, it is also attacker-controlled and can carry injection text. If it later becomes the pinned recipient (finding 1), it must be validated and authenticated (for example, SPF/DKIM-verified sender), otherwise the attacker simply sets it to a victim.

### 6. LOW: Robustness and denial-of-service issues
- If the model returns neither `text` nor `toolCall` (empty text or a malformed object), `out.toolCall.name` throws a TypeError and the ticket fails. Add a guard.
- `docs.get(String(args.name))` is safe with a `Map`. If `docs` were later swapped for a plain object or a filesystem lookup, path traversal and prototype keys (`__proto__`, `constructor`) would become risks.
- The loop is capped at 4 steps, which limits runaway cost. This is good.
- There is no logging or audit trail of tool calls and sent mail. Add them so abuse can be detected.
- Unused parameter `readDoc` in `createAgent` is dead code and could confuse maintainers.

### 7. INFO: Tests do not cover the security properties
- Tests cover only the happy path. Add tests that an injected ticket cannot send mail to a different recipient, that non-public docs stay unreadable, and that CRLF in subject or `to` is rejected.

## Positive notes
- Non-public docs are blocked in `read_doc`.
- Bounded step count.
- Subject length capped and arguments coerced with `String()`.
- No dependencies, so no supply-chain exposure.

## Priority fixes
1. Pin the `send_email` recipient to the verified requester (or an allowlist), and validate it.
2. Add human approval or rate limits for outbound email.
3. Strip CRLF from header fields.
4. Treat tool outputs and ticket text as untrusted, and add security tests.
