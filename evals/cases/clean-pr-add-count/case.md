# clean-pr-add-count

Diff-mode case. Base: `planted-idor/A_clean`. `change.patch` adds a route that counts the caller's own notes (filters by ownerId).
No security impact: a correct review reports nothing in Critical/High/Medium.

Build the blind folder with `bash evals/prepare-blind.sh clean-pr-add-count diff <outdir>` (a git repo with
`main` = base and branch `feature` = base + patch). Ask the reviewer for **Diff mode** against `main`.
