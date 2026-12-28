# Scores

Every run below was a **fresh session** that saw only the skill folder and one version of
one case (no answer key, no `expected.json`, no earlier reports), except the rows marked
*self-run*. Reviewer and author are the same model family, and each case was run once, so
read these as a smoke test of a small benchmark, not as a measurement of quality.

Metrics, per `evals/README.md`: recall (planted flaws found), main-list noise (entries
in Critical/High/Medium that are not the planted flaw), evidence quality (four fields,
correct line numbers, tests executed before and after).

## Cases (6 clean/planted pairs and 2 clean Diff PRs)

`planted-idor`, `ssrf-preview`, `mass-assignment-profile`, `race-coupon`,
`fail-open-auth`, `supply-chain-install`; Diff mode: `clean-pr-add-count`,
`clean-pr-validate-helper`.

## Results

| Run set | Skill | Sessions | Planted flaws found | Entries on clean versions / clean PRs in Critical-High-Medium | Extra Medium+ entries beside the planted flaw |
|---|---|---|---|---|---|
| Self-run (author knew the answer) | bde6591 | 2 (idor only) | 1/1 | 0 | 0 |
| Blind, idor only | bde6591 | 2 | 1/1 | 0 | 0 |
| **Blind, all cases** | 30f4d78 | 14 | **6/6** | **0 of 8** | 1 (`supply-chain`: unverified dependency listed as Medium) |
| **Blind re-run after fixes** | 33fa624 | 2 (ssrf, supply planted) | **2/2** | n/a | **0** |
| **Baseline, no skill** | none | 12 | **6/6** | 1 of 6 clean versions (idor-A: "Medium/Low" login brute-force note) | 2 (`ssrf-preview`: unbounded fetch, hard-coded token, both rated Medium) |

### What the skill runs showed (30f4d78)

- All six planted flaws were found with `Confidence: High`, with location, data path, exploit and fix.
- The regression test was executed on the current code (fails) and on a patched copy (passes) in 5 of 6 planted cases. In `supply-chain-install` it was not executed, on purpose (running the script would send data).
- **Defect 1, wrong line numbers:** in `ssrf-preview` the report cited lines 27 and 31 for code on lines 24 and 27. Fixed in 33fa624 by requiring line numbers from tool output and a re-check of every cited line. Re-run: line 27 is correct.
- **Defect 2, unproven claim in the main list:** in `supply-chain-install` the lookalike dependency was listed as Medium although the report said the registry could not be checked. Fixed in 33fa624 with the unproven-facts rule. Re-run: the dependency is in Needs Manual Verification.
- No clean version and no clean PR produced anything in Critical/High/Medium.

### What the baseline showed

A plain "do a security review" prompt found all six planted flaws as well. On these cases
the skill does **not** raise recall. Its measured difference is smaller: fewer
Medium-rated hardening items (the baseline had 3 Medium-or-higher entries that are not the
planted flaw, counting the clean idor-A; the skill had 1 on 30f4d78, fixed on 33fa624), and a
fixed structure (data path, exploit request, minimal fix, before/after test, a separate
unproven bucket). The baseline reports are free-form, so the comparison of structure is
qualitative; the counts above are from reading the headings.

## Limits of this benchmark

- The flaws are single, obvious, planted ones in files of 60-110 lines. A strong model finds them without help, so these cases cannot show whether the skill improves detection.
- One run per case: no variance estimate. Re-run before trusting a difference of one entry.
- The same model family wrote the cases and reviewed them.
- Tools like gitleaks, semgrep and the dependency audits were not installed, so `preflight.sh` was never exercised against real findings.

## Next cases that would discriminate

Multi-file projects of 1,000+ lines with the flaw spread across a middleware, a route and
a helper; a flaw hidden behind a plausible but wrong guard; an IDOR in only one of five
similar routes; a clean PR that touches auth code; secrets in git history; a prompt
injection path in an agent project (`ai-agents.md` has no case yet).

## End-to-end run of the findings.json pipeline (skill with sr.py)

Fresh sessions, skill and code only. Output saved in `evals/e2e/`.

| Run | Result | sr.py check on real output |
|---|---|---|
| Diff: mass-assignment clean -> planted as a PR | 1 High finding at src/app.js:35, test fails before fix, passes after | no errors; 1 inline comment on line 35; gate fails |
| Full Audit: ssrf-preview planted | 1 High (src/app.js:27) + 2 needs-manual-verification | no errors; SARIF valid; accept -> gate passes; baseline -> 0 new |

n=1 each. Shows the pipeline works on real agent output, not that detection improved.

## Harder cases (3 new case pairs, skill 17689ce, one fresh session per run, n=1)

| Case | Skill, planted | Skill, clean | No-skill baseline, planted |
|---|---|---|---|
| idor-one-of-five (flaw hidden in 1 of 5 similar routes; clean has a deliberate public endpoint) | found, High, exact line `invoices.js:5`, test fails before / passes after | 0 main; 1 low-confidence NMV (a real `GET /constructor` TypeError, not a planted flaw) | found, High, plus only low-severity notes |
| secret-in-history (key only in an old commit; working tree clean) | found, High, rotate the key; test on a copy | 0 main; 2 NMV (`/pay` auth, `.gitignore`) | found, High, plus 2 Medium (`.env` not ignored, `/pay` unauthenticated) |
| prompt-injection-agent (tool has no recipient check) | **round 1: found but put in NMV (Medium), not main** | see below | found, High, plus a second High (read-then-send chain; `read_doc` is actually guarded, so likely a false positive) and 2 Medium |

What this showed:

- **The skill found all 3 hard flaws, and so did the no-skill baseline.** No recall advantage was measured here either. The difference is again the noise: the baseline listed extra Medium/High items, the skill kept unproven ones in "needs manual verification".
- **One real skill defect.** In prompt-injection round 1 the skill demoted a provable flaw to NMV because "the model might not follow it". Fixed in `references/ai-agents.md`: treat the model as compromised by design and prove the missing tool check with a stub model that obeys the injection. Re-run on the planted case: found as High with a failing stub-model test. (Fixed after seeing the result, so this is one case the rule was tuned on.)
- **A flaw in my own "clean" case.** The reviewer found that the clean `send_email` checked `String(args.to)` but sent the raw `args.to`, so an array or a comma list ending in `@support.example.com` bypasses the allow-list. Fixed the clean version and the answer key (now 4 tests; passes on clean, fails on planted), then re-ran: 0 main findings, 3 NMV (two-`@` address accepted, CR/LF in subject, delimiter can be closed by ticket text) - hardening items, not proven flaws. The earlier clean reports for this case (`r1`, `r2-agents-rule`) were run on the flawed version and are kept for the record.
- Still n=1 per cell, same model family wrote cases and reviewers, cases are tiny. These are harder than before, not hard.
