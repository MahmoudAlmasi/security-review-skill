# security-review-skill

An agent skill for security review of code, tuned for code written with AI agents.

It tries to be useful rather than loud:

- **Map before hunt.** The agent must first list entry points, the auth model and trust boundaries.
- **No proof, no report.** A finding needs file:line with quoted code, a source-to-sink path, a short PoC and a minimal fix. Everything else goes to a separate *Needs Manual Verification* list with a confidence label.
- **Deterministic tools first.** `scripts/preflight.sh` runs gitleaks/trufflehog, semgrep and dependency audits if they are installed, and the agent verifies their output.
- **Aimed at AI-code blind spots.** Missing authorization on new routes, SSRF, mass assignment, races, fail-open error handling, hallucinated packages, unsafe defaults.
- **Two modes.** Diff (fast, before a commit) and Full Audit.
- **Tests, not advice.** For serious findings it proposes a regression test in your own framework that fails before the fix and passes after.

## Layout

```
skills/security-review/
  SKILL.md                      core: modes, gate, evidence rule, output format
  references/                   loaded only when relevant to the stack
    auth-idor.md
    web-api.md
    ai-generated-code.md
  scripts/preflight.sh          optional, never installs anything
evals/                          cases and scoring (precision / recall)
```

## Install

Copy `skills/security-review/` into your agent's skills folder, for example
`~/.claude/skills/security-review/` for Claude Code or `.claude/skills/` inside a project.

## Status

Early version. Not a replacement for a professional audit or penetration test. The skill
reports what it can prove from the code it was given; absence of findings is not proof of safety.
Quality is measured with the cases in `evals/`.

## License

MIT
