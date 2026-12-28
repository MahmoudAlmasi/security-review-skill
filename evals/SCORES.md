# Scores

| Date | Skill version | Case | Blind? | Recall | Precision | Evidence compliance | False alarms (clean) |
|---|---|---|---|---|---|---|---|
| 2026-12-28 | bde6591 | planted-idor | **No** | 1/1 | 1/1 | 1/1 | 0 |

**Read this row as a format check, not a quality score.** The case and the review were
produced in the same session by the same model, so the reviewer knew where the bug was.
It shows that the report format works end to end and that the answer-key test separates
the two versions (passes on A, fails on B). A real score needs a blind run: a fresh
session with only `A_clean/` or `B_planted/` and the skill, nothing else.

Next cases to add: SSRF, mass assignment, a race on a balance, a fail-open auth catch, a
hallucinated dependency, and 3-4 clean PRs.
