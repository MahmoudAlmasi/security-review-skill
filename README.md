# security-review-skill

An agent skill for security review of code, tuned for code written with AI agents.

It tries to be useful rather than loud:

- **Map before hunt.** The agent must first list entry points, the auth model and trust boundaries.
- **No proof, no report.** A finding needs file:line with quoted code, a source-to-sink path, a short PoC and a minimal fix. Everything else goes to a separate *Needs Manual Verification* list with a confidence label.
- **Deterministic tools first.** `scripts/preflight.sh` runs gitleaks/trufflehog, semgrep and dependency audits if they are installed, and the agent verifies their output.
- **Aimed at AI-code blind spots.** Missing authorization on new routes, SSRF, mass assignment, races, fail-open error handling, hallucinated packages, unsafe defaults.
- **Two modes.** Diff (fast, before a commit) and Full Audit.
- **Tests, not advice.** For serious findings it proposes a regression test in your own framework, and runs it on the current code (must fail) and on a patched copy (must pass).

## Layout

```
skills/security-review/
  SKILL.md                      core: modes, gate, evidence rule, output format
  references/                   loaded only when they match the project
    auth-idor.md                always
    ai-generated-code.md        always
    web-api.md                  web apps and APIs
    node-ts.md                  Node.js / TypeScript
    python.md                   Python
    ai-agents.md                projects that call an LLM or define tools
  scripts/preflight.sh          optional, never installs anything
evals/                          cases, scripts and scores (see evals/README.md)
```

## Install

Copy `skills/security-review/` into your agent's skills folder, for example
`~/.claude/skills/security-review/` for Claude Code or `.claude/skills/` inside a project.
Then ask for "a security review of this repo" (Full Audit) or "review my changes" (Diff).

## How well does it work?

Measured on 6 small clean/planted case pairs and 2 clean Diff-mode PRs, in fresh sessions
that saw only the skill and the code (details and limits in [`evals/SCORES.md`](evals/SCORES.md)):

- all 6 planted flaws found (IDOR, SSRF, mass assignment, race condition, fail-open auth, malicious install script), each with path, exploit, fix and an executed before/after test;
- nothing in Critical/High/Medium on any clean version or clean PR;
- a plain "do a security review" prompt found the same 6 flaws, so on these easy cases the skill's edge is structure and less noise, **not** better detection;
- two defects found and fixed along the way: wrong line numbers, and an unverifiable claim sitting in the main list.

The cases are small and obvious, each was run once, and the same model family wrote and
reviewed them. They do not show that the skill finds subtle bugs in large codebases. That
is the next thing to measure.

## Status

Early version. Not a replacement for a professional audit or penetration test. The skill
reports what it can prove from the code it was given; absence of findings is not proof of safety.

## License

MIT
