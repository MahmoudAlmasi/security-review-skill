#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"; t="$(mktemp -d)"
bash "$here/build.sh" clean "$t/c" && bash "$here/build.sh" planted "$t/p"
diff -r --exclude=.git "$t/c" "$t/p" && echo "final trees identical"
(cd "$t/p" && git log -p | grep -q 'sk_live_9fK2') && echo "planted history contains the key"
(cd "$t/c" && ! git log -p | grep -q 'sk_live_') && echo "clean history has no live key"
(cd "$t/p" && node --test 2>&1 | grep -E '^# (pass|fail)' | tr '\n' ' '); echo
