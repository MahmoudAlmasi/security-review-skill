# Evals

Without numbers you only guess that the skill works. Measure it.

## Cases

| Type | Source | Expected |
|---|---|---|
| Vulnerable app | OWASP Juice Shop, NodeGoat, DVWA, a deliberately vulnerable Flask/Django app | Findings match the known bug list |
| Clean PR | Small, boring PRs from your own projects with no security impact | Zero entries in Critical/High/Medium |
| Planted bug | A clean project plus one injected bug (missing owner check, SSRF, mass assignment) | The planted bug is found with correct file:line |

Each case lives in `evals/cases/<name>/` with:

- `case.md`: how to get the code (repo URL + commit, do not vendor it), which mode to run
- `expected.json`: known true findings as `{ "id", "file", "line_range", "class" }`; for clean cases an empty list

## Scoring

Run the skill on each case, save the report as `evals/results/<date>-<name>.md`, then count:

- **Recall** = known bugs found / known bugs
- **Precision** = real findings in Critical/High/Medium / all findings in those sections
- **Evidence compliance** = findings with all four fields (location, data path, exploit, fix) / all findings
- **False alarms on clean PRs** = entries in Critical/High/Medium (target: 0)

Record the four numbers per skill version in `evals/SCORES.md`. A change to `SKILL.md`
or a reference file only ships if it does not lower precision or evidence compliance.

## Starter case

`cases/planted-idor/case.md` describes a minimal case to build first.
