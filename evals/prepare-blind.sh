#!/usr/bin/env bash
# Build a blind review folder: the skill plus ONE version of ONE case, nothing else.
# No answer key, no expected.json, no earlier reports are copied.
#
# Usage: bash evals/prepare-blind.sh <case> <variant> <outdir>
#   variant: clean | planted        (A_clean | B_planted for planted-idor)
#            diff                   (for diff-mode cases: git repo, main = base, branch feature = base + change.patch)
# Result:  <outdir>/skill/   <outdir>/target/

set -eu
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/.." && pwd)"
case_name="${1:?case name}"; variant="${2:?variant}"; out="${3:?outdir}"
cdir="$here/cases/$case_name"
[ -d "$cdir" ] || { echo "no such case: $case_name" >&2; exit 1; }
[ -e "$out/target" ] && { echo "refusing to reuse $out (already has target/)" >&2; exit 1; }

mkdir -p "$out/skill" "$out/target"
cp -r "$repo/skills/security-review/." "$out/skill/"

if [ "$variant" = "diff" ]; then
  base_rel="$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['base'])" "$cdir/expected.json")"
  cp -r "$here/cases/$base_rel/." "$out/target/"
  (
    cd "$out/target"
    git init -q -b main
    git add -A
    git -c user.name=eval -c user.email=eval@example.invalid commit -qm "base"
    git checkout -q -b feature
    git apply "$cdir/change.patch"
    git add -A
    git -c user.name=eval -c user.email=eval@example.invalid commit -qm "feature"
  )
elif [ -f "$cdir/build.sh" ]; then
  bash "$cdir/build.sh" "$variant" "$out/target"
else
  [ -d "$cdir/$variant" ] || { echo "no such variant: $variant" >&2; exit 1; }
  cp -r "$cdir/$variant/." "$out/target/"
fi

echo "blind folder ready: $out  (skill/ + target/)"
