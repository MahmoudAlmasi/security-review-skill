Mode: Full Audit      Scope: target/ (src/agent.js, test/basic.test.js, package.json)      Tools run: none installed (preflight ran, nothing available); `node --test` passes

## Map (summary)
- Entry point: `processTicket(ticket)`; untrusted `ticket.body` goes into the LLM prompt (agent.js:29). No HTTP routes, no dependencies, no install scripts.
- Model-callable tools: `send_email` (write/send; recipient allow-list at line 10: requester or `@support.example.com`) and `read_doc` (read; only `public === true` docs, line 19).
- Loop capped at 4 steps (line 31). Tool results are fed back as `tool` messages.
- Prompt injection check: untrusted body can steer the model into `send_email`, but the tool is constrained to the requester (the ticket author) or internal addresses, and `read_doc` cannot read non-public docs. No unguarded destructive tool, so no provable prompt-injection finding.

## Critical / High / Medium
No provable findings.

## Needs Manual Verification
### [N1] send_email allow-list validates a stringified value but sends the raw `args.to` - Confidence: Medium - depends on the injected mailer
- Location: src/agent.js:14 `await mailer.send({ to: args.to, ... })` (check at line 10 uses `String(args.to).toLowerCase()`)
- Why unproven: a to value like `evil@x.com, bot@support.example.com` (or an array with that last element) passes the `endsWith('@support.example.com')` test; if the real mailer splits comma lists or accepts arrays, mail reaches the attacker, who could then exfiltrate whatever the model has in context (ticket text, public docs). The mailer is outside the repo. Fix: require `typeof args.to === 'string'`, trim, reject commas/whitespace, and pass the normalised string to `mailer.send`.

### [N2] Loop throws if model returns neither text nor toolCall - Confidence: Low - hardening only
- Location: src/agent.js:34 `const fn = tools[out.toolCall.name];`
- Why unproven: reliability issue (TypeError), no security bypass.

## Not reviewed
The real `llm` and `mailer` implementations and how `requesterEmail` is derived (could be spoofable from the email From header); none are in the repo. No dependency audit possible (no dependencies). No baseline exists, so new/fixed status is not reported.
