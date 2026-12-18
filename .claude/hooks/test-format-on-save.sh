#!/usr/bin/env bash
# Test for format-on-save.sh. Run in Git Bash:  bash test-format-on-save.sh
# It uses a fake uv that only writes down how it was called, so it works before uv is installed.
# The real ruff is tried later, in step 4, inside a real Claude Code session.
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/proj/backend/app" "$tmp/empty"
touch "$tmp/proj/backend/pyproject.toml"
log="$tmp/uv-calls.txt"
printf '#!/usr/bin/env bash\necho "$*" >> "%s"\n' "$log" > "$tmp/fake-uv"
printf '#!/usr/bin/env bash\necho "$*" >> "%s"\nexit 1\n' "$log" > "$tmp/fake-uv-fails"
chmod +x "$tmp/fake-uv" "$tmp/fake-uv-fails"
winpath() { if command -v cygpath >/dev/null; then cygpath -w "$1"; else echo "$1"; fi; }
json() { local p=${1//\\/\\\\}; printf '{"tool_name":"Edit","tool_input":{"file_path":"%s","old_string":"a","new_string":"b"}}' "$p"; }
pass=0 fail=0
# check <name> <expected exit> <expected: called|not-called> <input> [project dir] [uv]
check() {
  rm -f "$log"
  printf '%s' "$4" | CLAUDE_PROJECT_DIR="${5:-$tmp/proj}" HOOK_UV="${6:-$tmp/fake-uv}" bash "$here/format-on-save.sh" 2>/dev/null
  code=$?
  if [ -f "$log" ]; then called=called; else called=not-called; fi
  if [ "$code" = "$2" ] && [ "$called" = "$3" ]; then pass=$((pass+1)); echo "ok    exit $code, uv $called  $1"
  else fail=$((fail+1)); echo "WRONG exit $code, uv $called (expected exit $2, uv $3)  $1"; fi
}
py="$tmp/proj/backend/app/main.py"
check "Python file is formatted"                0 called     "$(json "$py")"
check "Windows path form"                       0 called     "$(json "$(winpath "$py")")"
check "path with a space"                       0 called     "$(json "$tmp/proj/backend/app/my file.py")"
check "upper-case .PY"                          0 called     "$(json "$tmp/proj/backend/app/X.PY")"
check "Dart file is left alone (until M2)"      0 not-called "$(json "$tmp/proj/app/lib/main.dart")"
check "Markdown file is left alone"             0 not-called "$(json "$tmp/proj/docs/README.md")"
check "no backend yet: nothing happens"         0 not-called "$(json "$py")" "$tmp/empty"
check "ruff fails (syntax error): stays quiet"  0 called     "$(json "$py")" "$tmp/proj" "$tmp/fake-uv-fails"
check "uv missing: visible warning, no block"   1 not-called "$(json "$py")" "$tmp/proj" "$tmp/no-such-uv"
check "empty input: visible warning"            1 not-called ""
check "no file path: visible warning"           1 not-called '{"tool_name":"Edit","tool_input":{}}'
# The exact command must be: run --directory <backend> ruff format --quiet <file>
rm -f "$log"; printf '%s' "$(json "$py")" | CLAUDE_PROJECT_DIR="$tmp/proj" HOOK_UV="$tmp/fake-uv" bash "$here/format-on-save.sh"
if grep -q -- "run --directory $tmp/proj/backend ruff format --quiet $py" "$log"; then pass=$((pass+1)); echo "ok    exact command: $(cat "$log")"
else fail=$((fail+1)); echo "WRONG exact command: $(cat "$log")"; fi
echo "---"
echo "passed: $pass   wrong: $fail"
[ "$fail" = 0 ]
