#!/usr/bin/env bash
# PostToolUse hook for Edit and Write: formats a Python file with ruff right after Claude changed it.
# Only .py files, only when backend/pyproject.toml exists. Dart (M2) and C++ (M3) come later.
# It never blocks Claude. If it cannot do its job, it says so in one line (exit 1 = visible, not blocking).
# Decided 11 Dec 2026, provisional: Matthew judges it after using it.

uv_cmd=${HOOK_UV:-uv}   # the tests replace uv with a fake one

warn() { echo "format-on-save: $1" >&2; exit 1; }

IFS= read -r -d '' input || true
[ -n "$input" ] || warn "got no input, nothing was formatted."

# 1. Take the file path out of the JSON text (no jq, no python, like block-git.sh).
find_path='"file_path"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"'
[[ $input =~ $find_path ]] || warn "could not read the file path, nothing was formatted."
f=${BASH_REMATCH[1]}
f=${f//'\\'/\\}       # JSON \\ is one backslash (Windows paths)
f=${f//'\/'/\/}
f=${f//\\//}          # C:\Users\... becomes C:/Users/..., which Git Bash and ruff both accept

# 2. Only Python files.
case "${f,,}" in *.py) ;; *) exit 0 ;; esac

# 3. Only when the backend project exists (it starts in slice 1).
backend="${CLAUDE_PROJECT_DIR:-.}/backend"
[ -f "$backend/pyproject.toml" ] || exit 0

command -v "$uv_cmd" >/dev/null 2>&1 || warn "uv was not found, so $f was not formatted."

# 4. Format. A file with a syntax error cannot be formatted; that is normal in the middle of an edit,
#    and the check command will show the error, so stay quiet then.
"$uv_cmd" run --directory "$backend" ruff format --quiet "$f" >/dev/null 2>&1
exit 0
