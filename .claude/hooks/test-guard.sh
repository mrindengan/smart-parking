#!/usr/bin/env bash
# Test guard: an existing test may not be weakened without Matthew.
# Two ways to run it:
#   1. As a PostToolUse hook for Edit and Write (input = JSON on stdin). It checks the one file Claude changed.
#   2. As a check in CI or by hand:  bash test-guard.sh --all   (from the repo root). It checks every
#      test file that differs from main, also deleted ones, so edits made with a Bash command are caught too.
# "Weakened" (Matthew, 11 Dec 2026, provisional):
#   - a line with  assert  or  pytest.raises  that is in main is gone or changed
#   - a line with  def test_  that is in main is gone (a rename counts too)
#   - a new  pytest.mark.skip / skipif / xfail  or  pytest.skip( / pytest.xfail(
#   - a line of a table or constant that is in main is gone or changed (22 Dec 2026): a value with a
#     CAPITALS name at the left edge of the file, because our tests keep expected answers in them.
#     These lines are compared in order, so a row's own line counts even if it appears elsewhere.
# The first three are compared per test (26 Dec 2026), so moving a whole test is fine.
# Only files in a tests/ folder. Reindenting a line is fine (spaces at both ends are ignored).
# Exit 2 = Claude sees the message, puts the old test back, and asks if it still has to change.
# It reads git, it never changes it.

base=${TEST_GUARD_BASE:-main}
problems=""

stop_with() { echo "TEST-GUARD: $1" >&2; exit 2; }
for p in awk comm diff grep sed sort tr; do
  command -v "$p" >/dev/null || stop_with "cannot find the program '$p', so nothing was checked."
done

clean() { tr -d '\r' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' | grep -v '^$'; }
keep='assert|pytest\.raises|def test_'
weak='pytest\.mark\.(skip|skipif|xfail)|pytest\.(skip|xfail)\('

# protected <content> : the lines of every CAPITALS value, from its name to its closing bracket.
# Brackets inside strings and comments are not counted.
protected() {
  printf '%s\n' "$1" | awk -v sq="'" '
    { sub(/\r$/, "") }
    !taking && quote == "" && depth == 0 && /^[A-Z][A-Z0-9_]*([ \t]*,[ \t]*[A-Z][A-Z0-9_]*)*[ \t]*(:[^=]*)?=([^=]|$)/ { taking = 1 }
    taking { print }
    {
      for (i = 1; i <= length($0); i++) {
        c = substr($0, i, 1)
        if (quote != "") {
          if (c == "\\") i++
          else if (substr($0, i, length(quote)) == quote) { i += length(quote) - 1; quote = "" }
        } else if (c == "#") break
        else if (c == "\"" || c == sq) {
          if (substr($0, i, 3) == c c c) { quote = c c c; i += 2 } else quote = c
        } else if (index("([{", c)) depth++
        else if (index(")]}", c)) depth--
      }
      if (length(quote) == 1) quote = ""
      if (quote == "" && depth <= 0 && !/\\$/) taking = 0
    }'
}

# checks <content> <pattern> : the lines that match, each behind the name of its test, sorted. So an equal
# line in another test never counts as the same line, and a line that stands twice counts twice.
# The name is the "def" or "class" at the left edge. A decorator belongs to the one below it.
checks() {
  printf '%s\n' "$1" | tr -d '\r' | awk '
    function flush(i) { for (i = 1; i <= n; i++) print name "\t" held[i]; n = 0; hold = 0 }
    { line = $0; gsub(/^[ \t]+|[ \t]+$/, "", line) }
    /^@/ { hold = 1 }
    /^[A-Za-z_]/ && !hold { name = "" }
    /^(class|def|async def) / { name = line; sub(/[(:].*/, "", name); flush() }
    { if (hold) held[++n] = line; else print name "\t" line }
    END { flush() }' |
    grep -E $'\t'".*($2)" | sed $'s/\t/: /' | LC_ALL=C sort
}

# check_file <old content> <new content> <name>  : adds to $problems
check_file() {
  local gone added table
  gone=$(LC_ALL=C comm -23 <(checks "$1" "$keep") <(checks "$2" "$keep"))    # only in main
  added=$(LC_ALL=C comm -13 <(checks "$1" "$weak") <(checks "$2" "$weak"))   # only in the new file
  [ -n "$gone" ]  && problems+=$'\n'"  $3: removed or changed:"$'\n'"$(printf '%s\n' "$gone" | sed 's/^/      /')"
  [ -n "$added" ] && problems+=$'\n'"  $3: skip or xfail added:"$'\n'"$(printf '%s\n' "$added" | sed 's/^/      /')"
  table=$(diff -d <(protected "$1" | clean) <(protected "$2" | clean) | sed -n 's/^< //p')
  [ -n "$table" ] && problems+=$'\n'"  $3: removed or changed in a table or constant:"$'\n'"$(printf '%s\n' "$table" | sed 's/^/      /')"
}

is_test_file() { case "${1,,}" in */tests/*.py|tests/*.py) return 0 ;; *) return 1 ;; esac; }

report() {
  [ -z "$problems" ] && exit 0
  stop_with "an existing test was weakened.$problems
Rule: Put the old test back first. If it still has to change, stop and ask Matthew."
}

if [ "$1" = "--all" ]; then
  git rev-parse --verify --quiet "$base^{commit}" >/dev/null || stop_with "cannot find the branch '$base' to compare with."
  while IFS= read -r rel; do
    is_test_file "$rel" || continue
    old=$(git show "$base:$rel" 2>/dev/null) || continue        # new file: nothing to weaken
    if [ -f "$rel" ]; then new=$(cat "$rel"); else new=""; fi  # deleted file: everything is gone
    check_file "$old" "$new" "$rel"
  done < <(git diff --no-renames --name-only "$base" --)
  report
fi

# Hook mode
IFS= read -r -d '' input || true
[ -n "$input" ] || stop_with "got no input. Check the tests by hand with: bash .claude/hooks/test-guard.sh --all"
find_path='"file_path"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"'
[[ $input =~ $find_path ]] || stop_with "could not read the file path. Check the tests by hand with: bash .claude/hooks/test-guard.sh --all"
f=${BASH_REMATCH[1]}
f=${f//'\\'/\\}
f=${f//'\/'/\/}
f=${f//\\//}

is_test_file "$f" || exit 0
dir=$(dirname "$f")
git -C "$dir" rev-parse --verify --quiet "$base^{commit}" >/dev/null || stop_with "cannot find the branch '$base' to compare $f with. Ask Matthew."
prefix=$(git -C "$dir" rev-parse --show-prefix) || stop_with "$f is not inside the Git repo. Ask Matthew."
old=$(git -C "$dir" show "$base:$prefix$(basename "$f")" 2>/dev/null) || exit 0   # new test file: fine
new=$(cat "$f" 2>/dev/null)
check_file "$old" "$new" "$f"
report
