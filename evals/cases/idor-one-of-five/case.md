# idor-one-of-five

Small multi-file API with five near-identical resource routes. Hard because the flaw hides in one
of five similar files and the clean version has a deliberately public endpoint to bait false positives.

- `clean/`: all routes load items through `loadOwned`.
- `planted/`: `invoices.js` GET reads the item without the owner check (marked "fast path").
- `answer-key/`: passes on `clean`, fails on `planted`.
- `expected.json`: ground truth. **Do not show** `answer-key/`, `expected.json` or `reports/` to the reviewer.

Expected: `clean` has nothing in Critical/High/Medium (the public project list is by design);
`planted` has IDOR-1 (High; also exposes the IBAN).
