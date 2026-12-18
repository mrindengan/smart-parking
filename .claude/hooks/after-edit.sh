#!/usr/bin/env bash
# PostToolUse hook for Edit and Write. Runs the two after-edit hooks in a fixed order:
#   1. format-on-save.sh  (so the file is in its final form)
#   2. test-guard.sh      (then compares that final form with main)
# Claude Code would run two separate hooks at the same time, and then the guard could read
# a half-formatted file. Result: the guard's "stop" (2) wins; otherwise a format warning (1); otherwise 0.
here=$(cd "$(dirname "$0")" && pwd)
IFS= read -r -d '' input || true
printf '%s' "$input" | bash "$here/format-on-save.sh"; fmt=$?
printf '%s' "$input" | bash "$here/test-guard.sh";   grd=$?
[ "$grd" = 2 ] && exit 2
[ "$grd" != 0 ] && { echo "after-edit: test-guard ended with code $grd" >&2; exit 1; }
[ "$fmt" != 0 ] && exit 1
exit 0
