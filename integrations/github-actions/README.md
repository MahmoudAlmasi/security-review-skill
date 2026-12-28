# GitHub Actions: security review on every pull request

`security-review.yml` runs the skill in Diff mode on each pull request, checks the
result with `sr.py`, and then:

- posts the findings as **inline comments** on the changed lines (findings outside the diff go into the summary),
- uploads **SARIF** so they appear in GitHub code scanning,
- **fails the job** if there is an open finding at or above a severity and confidence you choose.

## Set up

1. Add a repository secret `ANTHROPIC_API_KEY`.
2. Copy `security-review.yml` to `.github/workflows/security-review.yml`.
3. Pin `SKILL_REF` to a commit SHA or tag of this repository that you have read. A branch name moves under you.
4. Optional: change the gate in the last step, `--fail-on high --min-confidence medium`.

## How the pieces fit

| Step | Who does it | Deterministic? |
|---|---|---|
| Review the diff, write `findings.json` | the agent, via `anthropics/claude-code-action` | no |
| `sr.py check`: schema, evidence rule, cited lines really hold the quoted code, accepted risks, baseline | script | yes |
| `sr.py sarif`, `sr.py comments` | script | yes |
| Post review, upload SARIF | GitHub CLI / `upload-sarif` | yes |
| `sr.py gate`: exit code | script | yes |

If the agent cites a wrong line, `check` fails the job before anything is posted.

## Accepting a risk (so it stops blocking and commenting)

Every comment shows the finding's fingerprint. On your machine:

```
python3 .claude/skills/security-review/scripts/sr.py accept <fingerprint> --reason "why this is fine" --days 90
```

Commit `.security-review/accepted.json`. The entry expires after the given days and the
finding returns, so accepted risks get looked at again. The agent is told never to add
acceptances itself.

## Security notes

- Runs only for pull requests from the same repository. Do not switch it to `pull_request_target` to review forks: that runs with secrets while reading code the contributor controls.
- The agent reads untrusted code, so the workflow limits its tools (`--allowedTools`): no network access from the shell, only `git diff/log/show`, `sr.py` and `preflight.sh`. Keep that list short.
- Text written by the model goes into PR comments. `sr.py` breaks `@mentions` and caps the length.
- Reviews are advice. A passing gate does not mean the code is safe.

## What has and has not been tested

- Tested (unit tests in `tests/`): validation, line checks, fingerprints, accepted risks, baseline, SARIF output, inline-comment placement against real git diffs, the gate.
- **Not run on GitHub.** The workflow was written from Anthropic's published action inputs (`anthropic_api_key`, `prompt`, `claude_args`). Run it on a throwaway repository first. Things most likely to need adjusting: the `--allowedTools` list, whether your plan has code scanning for the SARIF upload, and the review API call for very large diffs.
