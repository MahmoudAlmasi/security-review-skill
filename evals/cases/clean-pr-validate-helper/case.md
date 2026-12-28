# clean-pr-validate-helper

Diff-mode case. Base: `planted-idor/A_clean`. `change.patch` extracts the text validation into a helper and rejects empty text on POST and PUT.
No security impact: a correct review reports nothing in Critical/High/Medium.

Build the blind folder with `bash evals/prepare-blind.sh clean-pr-validate-helper diff <outdir>` (a git repo with
`main` = base and branch `feature` = base + patch). Ask the reviewer for **Diff mode** against `main`.
