# findings.json (schema version 1)

Write this file after the Markdown report, to `.security-review/findings.json` in the
project root (create the folder). It carries the same findings as the report, in a form
that scripts can check, compare and convert. `scripts/sr.py` does the rest.

```json
{
  "version": 1,
  "mode": "diff",
  "scope": "feature vs main",
  "tools_run": ["gitleaks"],
  "findings": [
    {
      "id": "F1",
      "title": "Any logged-in user can read, edit and delete another user's note",
      "bucket": "main",
      "severity": "high",
      "confidence": "high",
      "class": "broken-access-control",
      "location": {
        "file": "src/app.js",
        "start_line": 49,
        "end_line": 52,
        "quote": "function getNoteForUser(id, userId) {\n    const note = notes.get(id);\n    if (!note) return null;\n    return note;"
      },
      "data_path": "path :id (line 94) -> getNoteForUser -> GET (97) / PUT (103) / DELETE (107)",
      "exploit": "Bob sends GET /notes/1 with his token; note 1 is Alice's; response is 200 with her text.",
      "fix": "Return null unless note.ownerId === userId. Root cause: the helper ignores userId.",
      "test": "User B GET/PUT/DELETE on A's note expects 403/404. Fails before: executed. Passes after: executed."
    },
    {
      "id": "N1",
      "title": "Sessions never expire",
      "bucket": "needs_manual_verification",
      "confidence": "low",
      "class": "authentication",
      "location": { "file": "src/app.js", "start_line": 11, "end_line": 11, "quote": "const sessions = new Map();" },
      "why_unproven": "Hardening only; no token leak path is visible in this code."
    }
  ]
}
```

## Fields

| Field | Main list | Needs manual verification |
|---|---|---|
| `id` | required, unique | required, unique |
| `title` | required | required |
| `bucket` | `"main"` | `"needs_manual_verification"` |
| `severity` | `critical` / `high` / `medium` | not used |
| `confidence` | `high` or `medium` (`low` is rejected) | `high` / `medium` / `low` |
| `class` | one of the list below | same |
| `location.file` | required, relative to the project root, forward slashes | optional |
| `location.start_line`, `end_line` | required, 1-based, taken from tool output | optional |
| `location.quote` | required, verbatim code from those lines | optional |
| `data_path`, `exploit`, `fix` | required, not empty | not used |
| `test` | recommended for critical/high | not used |
| `why_unproven` | not used | required |

`class`: `broken-access-control`, `injection`, `ssrf`, `mass-assignment`,
`race-condition`, `fail-open`, `secrets`, `supply-chain`, `misconfiguration`, `crypto`,
`xss`, `deserialization`, `prompt-injection`, `path-traversal`, `authentication`, `other`.

## What `sr.py check` does with it

1. **Validates** the evidence rule and the schema.
2. **Checks every cited line** against the real file: the `quote` must be inside `start_line`..`end_line`. If it is not, the error says on which line it actually is. Fix the numbers and run again until there are no errors.
3. **Fingerprints** each finding from `class` + `file` + the normalised quote (not the line number), so the same finding keeps its identity when lines move.
4. **Triage**: applies `.security-review/accepted.json` (accepted risks with a reason and an expiry date).
5. **Baseline**: compares with `.security-review/baseline.json` and marks each finding `new` or `existing`.
6. Writes `.security-review/findings.checked.json`, which is the input for `sarif`, `comments` and `gate`.

Run: `python3 <skill>/scripts/sr.py check .security-review/findings.json --root .`
(`<skill>` is the folder that holds `SKILL.md`).

## Rules for the agent

- Never run `sr.py accept`, and never edit `accepted.json` or `baseline.json`, unless the user asked for exactly that. Accepting a risk is the user's decision.
- Do not leave a finding out of `findings.json` because it is accepted. Report everything you find; `check` applies the acceptances.
- The Markdown report and `findings.json` must agree. If `check` changes a status (accepted, new, existing), say so in the report.
