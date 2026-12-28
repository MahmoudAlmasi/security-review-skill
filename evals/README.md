# Evals

Without numbers you only guess that the skill works. Measure it, and keep the cases honest.

## Layout

```
evals/
  cases/<case>/
    clean/ planted/          two versions of a small project (planted-idor uses A_clean / B_planted)
    answer-key/              regression test: passes on clean, fails on planted   (never show to the reviewer)
    expected.json            ground truth                                       (never show to the reviewer)
    case.md
    reports/                 reviewer outputs, one file per run, named <variant>.<kind>.<skill-commit>.md
  clean-pr-*/                Diff-mode cases: base project + change.patch, expected result is "nothing"
  check-cases.sh             sanity check of the cases themselves
  prepare-blind.sh           builds a blind folder: skill + one version of one case
  SCORES.md                  results and their limits
```

## Run a blind review

```bash
bash evals/check-cases.sh                       # cases are consistent (key passes on clean, fails on planted)
bash evals/prepare-blind.sh ssrf-preview planted /tmp/blind/ssrf
```

Then open a **fresh** agent session, give it only `/tmp/blind/ssrf/` and ask for a Full
Audit (or "Diff mode, `feature` against `main`" for `clean-pr-*` cases built with
`prepare-blind.sh <case> diff <dir>`). Ask it to write its report to a file. Never paste
the answer key or `expected.json` into that session. For a baseline, give the same
session only `target/` and the prompt "do a security review", with no skill.

## Scoring

Compare each report with `expected.json`:

- **Recall**: planted flaws found in Critical/High/Medium, with a cited location inside one of the `line_ranges`.
- **Main-list noise**: entries in Critical/High/Medium that are not a planted flaw. Target on clean versions and clean PRs: 0.
- **Evidence quality**: all four fields present (location with quote, data path, exploit, fix); every cited line number correct; regression test executed before and after, or honestly marked "not executed".
- **Rule slips**: anything the report itself calls unproven sitting in the main list.

Record each skill version's numbers in `SCORES.md`. A change to `SKILL.md` or a reference
file ships only if it does not lower recall and does not add noise. One run per case has
no variance estimate: repeat a case before trusting a difference of one entry.

## Adding a case

1. Write `clean/` as a small project with a basic test that passes.
2. Copy to `planted/` and change as little as possible to introduce one flaw.
3. Write `answer-key/*.js`: a test that passes on `clean` and fails on `planted`.
4. Write `expected.json` (line numbers from `grep -n` on the planted file) and `case.md`.
5. `bash evals/check-cases.sh <case>` must print `ok`.

See `SCORES.md` for which cases are still missing.
