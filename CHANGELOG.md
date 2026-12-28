# Changelog

## 0.2.0
- `sr.py`: validate findings (cited line must hold the quoted code), accepted risks with expiry, baseline, SARIF 2.1.0, inline PR comments, severity gate.
- `references/findings-schema.md`, `SKILL.md` section 7 (machine-readable output).
- GitHub Actions template for Diff mode (not yet run on GitHub).
- Harder eval cases: IDOR in 1 of 5 routes, secret only in git history, prompt injection into a tool.
- Rule fix for LLM-agent findings: treat the model as compromised and prove the missing tool check with a stub model.
- Unit tests for `sr.py` (21).

## 0.1.0
- Core skill: map before hunt, no proof no report, Diff and Full Audit, stack references, preflight script.
- Six clean/planted eval case pairs, two clean PRs, blind runs and a no-skill baseline.
