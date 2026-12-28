#!/usr/bin/env bash
# Sanity check for the eval cases (not a review of the skill).
# For every case: basic tests pass on both versions; the answer-key test passes on the
# clean version and FAILS on the planted version.
# Usage: bash evals/check-cases.sh [case-name ...]   (default: all cases)

set -u
here="$(cd "$(dirname "$0")" && pwd)"
cases_dir="$here/cases"
tmp="$(mktemp -d)"
bad=0

summary() { grep -E '^# (pass|fail)' | tr '\n' ' '; }

run_key() { # run_key <case> <version-dir-name>
  local c="$1" v="$2" work="$tmp/$1-$2"
  mkdir -p "$work"
  cp -r "$cases_dir/$c/$v/." "$work/"
  mkdir -p "$work/test"
  cp "$cases_dir/$c/answer-key/"*.js "$work/test/"
  (cd "$work" && node --test 2>&1)
}

names=("$@")
if [ ${#names[@]} -eq 0 ]; then
  for d in "$cases_dir"/*/; do names+=("$(basename "$d")"); done
fi

for c in "${names[@]}"; do
  [ -d "$cases_dir/$c/answer-key" ] || { echo "skip $c (no answer-key: diff-mode case)"; continue; }
  if [ -d "$cases_dir/$c/clean" ]; then good=clean; badv=planted; else good=A_clean; badv=B_planted; fi

  for v in "$good" "$badv"; do
    out="$(cd "$cases_dir/$c/$v" && node --test 2>&1 | summary)"
    case "$out" in *"# fail 0"*) ;; *) echo "FAIL basic tests: $c/$v ($out)"; bad=1;; esac
  done

  out_good="$(run_key "$c" "$good" | summary)"
  out_bad="$(run_key "$c" "$badv" | summary)"
  case "$out_good" in *"# fail 0"*) ;; *) echo "FAIL key must pass on $c/$good ($out_good)"; bad=1;; esac
  case "$out_bad" in *"# fail 0"*) echo "FAIL key must fail on $c/$badv ($out_bad)"; bad=1;; esac
  echo "ok   $c   key on $good: $out_good| key on $badv: $out_bad"
done

[ $bad -eq 0 ] && echo "ALL CASES CONSISTENT" || echo "SOME CASES INCONSISTENT"
exit $bad
