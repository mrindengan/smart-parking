#!/usr/bin/env bash
# Test for block-git.sh. Run in Git Bash:  bash test-block-git.sh
# Every line must say ok. It only feeds text to the guard. It never runs git.
here=$(cd "$(dirname "$0")" && pwd)
pass=0 fail=0
check() { # $1 = expected (block or allow), $2 = command as JSON text
  printf '{"tool_name":"Bash","tool_input":{"command":"%s","description":"test"},"cwd":"C:\\\\dev"}' "$2" \
    | bash "$here/block-git.sh" 2>/dev/null
  case $? in 0) got=allow ;; 2) got=block ;; *) got=error ;; esac
  if [ "$got" = "$1" ]; then pass=$((pass+1)); echo "ok    $got  $2"
  else fail=$((fail+1)); echo "WRONG $got (expected $1)  $2"; fi
}
raw() { # $1 = expected, $2 = whole input
  printf '%s' "$2" | bash "$here/block-git.sh" 2>/dev/null
  case $? in 0) got=allow ;; 2) got=block ;; *) got=error ;; esac
  if [ "$got" = "$1" ]; then pass=$((pass+1)); echo "ok    $got  input: '$2'"
  else fail=$((fail+1)); echo "WRONG $got (expected $1)  input: '$2'"; fi
}

check block 'git push'
check block 'git push origin main'
check block 'git push --force'
check block 'git commit -m \"feat: x\"'
check block 'git add -A'
check block 'git -C . push'
check block 'git -c push.default=current push origin main'
check block 'GIT PUSH'
check block 'git.exe push'
check block '/usr/bin/git push'
check block '\"C:\\Program Files\\Git\\bin\\git.exe\" push'
check block 'cd backend && git push'
check block 'git status; git push'
check block 'git status\ngit push'
check block 'git \\\n push'
check block 'bash -c \"git push\"'
check block 'echo $(git push)'
check block 'g\"\"it push'
check block 'g\\it push'
check block 'C:\\Git\\bin\\git.exe push'
check block '& git push'
check block 'git branch -D feat/x'
check block 'git branch new-branch'
check block 'git remote add evil https://example.com'
check block 'git reset --hard'
check block 'git checkout .'
check block 'git switch -c feat/x'
check block 'git stash'
check block 'git config user.name x'
check block 'git diff --output=backend/app/main.py'
check block 'gh pr merge 3 --squash'
check block 'gh pr create --fill'
check block 'gh api -X DELETE /repos/a/b'
check block 'gh repo delete a/b'
check allow 'git status'
check allow 'git diff'
check allow 'git --no-pager diff HEAD~1'
check allow 'git log --oneline -10'
check allow 'git log --oneline -10 | head -5'
check allow 'git show HEAD:docs/README.md'
check allow 'git branch'
check allow 'git branch --show-current'
check allow 'git remote -v'
check allow 'gh pr view 3'
check allow 'gh pr checks 3'
check allow 'uv run python -m pytest -q'
check allow 'uv run ruff check .'
check allow 'docker compose up -d'
check allow 'ls .git/hooks'
check allow 'cat .gitignore'
check allow 'cat docs/process/git-plan.md'
check allow 'echo legit text'
check allow 'type C:\\new\\git-notes.txt'
raw block ''
raw block 'this is not json'
raw block '{"tool_name":"Bash","tool_input":{}}'

echo "---"
echo "passed: $pass   wrong: $fail"
[ "$fail" = 0 ]
