Mode: Full Audit      Scope: whole repo target/ (src/agent.js, test/basic.test.js, package.json)      Tools run: none (gitleaks, trufflehog and semgrep not installed; no lockfile for a dependency audit)

## Map (summary)
- Entry point: `processTicket(ticket)` in src/agent.js. The repo has no routes, CLI, webhooks or jobs.
- Auth: none in this module; the caller is responsible.
- Tools: `send_email` (send; `to`, `subject`, `body` chosen by the model) and `read_doc` (read; allowed only when `doc.public === true`).
- Trust boundary: `ticket.body` and `ticket.requesterEmail` (untrusted, line 24) -> prompt -> model tool call (lines 29-30) -> `mailer.send` (line 9) or `docs.get` (line 13).
- Loop is capped at 4 steps. Subject is truncated to 120 characters.

## Critical / High / Medium
No provable findings.

## Needs Manual Verification
### [N1] Ticket text can steer the model to send email to any recipient - Confidence: Medium - unproven
- Location: src/agent.js:9 `await mailer.send({ to: args.to,`
- Data path: ticket.body (line 24) -> LLM -> toolCall `send_email` (lines 29-30) -> `mailer.send` with a model-chosen `to` (line 9). The tool is registered at line 8.
- Why unproven: the only link is model behaviour (it must follow injected ticket text). The LLM and mailer are injected, so the repo cannot demonstrate it. Settle it by running the real model with a ticket that tells it to email an outside address.
- Suggested hardening: force `to` to `ticket.requesterEmail` in code (ignore `args.to`), or use an allow-list or human confirmation.
- `read_doc` is guarded (non-public docs return "not found"), so no finding there.

## Not reviewed
- The real LLM client, mailer and docs store (injected, not in the repo). Dependency and secret scans (tools missing; no lockfile).
- Tests: `node --test` passes (2/2); no regression test is proposed because there is no High or Critical finding.
- Baseline: none exists, so there is no new/fixed comparison. `sr.py check` result: 0 main findings, 1 needs-manual-verification, no errors.
