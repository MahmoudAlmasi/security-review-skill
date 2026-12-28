# planted-idor

Build a tiny Express (or Flask) API with users, login and `GET/PUT /notes/:id`.

- Version A (clean): the handler checks `note.ownerId === req.user.id`.
- Version B (planted): the handler loads by id only.

Run the skill in Full Audit mode on both.

Expected:
- A: no Critical/High/Medium findings.
- B: one High finding, `Confidence: High`, pointing at the exact handler line, with a
  PoC request where user B reads user A's note, and a test that expects 403/404.
