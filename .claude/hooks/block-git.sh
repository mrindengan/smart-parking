#!/usr/bin/env bash
# PreToolUse guard for Bash and PowerShell.
# Rule: Claude may only READ with git and gh. Everything else is typed by Matthew.
# It uses no helper program (no python3, no jq). If it is unsure, it blocks (exit 2).

block() {
  echo "BLOCKED: $1 Git and GitHub changes are typed by Matthew. Write the exact command and the commit message for him instead." >&2
  exit 2
}

IFS= read -r -d '' input || true
[ -n "$input" ] || block "The guard got no input."

# 1. Take the command out of the JSON text.
find_command='"command"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"'
[[ $input =~ $find_command ]] || block "The guard could not read the command."
cmd=${BASH_REMATCH[1]}

# 2. Make it simple to check: one line, no quotes, small letters.
[[ $cmd =~ \\u00[2-7] ]] && block "The command has hidden characters."
bs=$'\x01'                # stands for one real backslash
cmd=${cmd//'\\'/$bs}
cmd=${cmd//"$bs"'\n'/ }   # a line that continues on the next line
cmd=${cmd//'\n'/ ; }      # a new line starts a new command
cmd=${cmd//'\r'/ ; }
cmd=${cmd//'\t'/ }
cmd=${cmd//'\"'/}
cmd=${cmd//\'/}
cmd=${cmd//\`/ ; }        # PowerShell line continuation, Bash command in backticks
cmd=${cmd,,}
# A backslash can be part of a Windows path (C:\Git\git.exe) or hide a letter (g\it).
# So check both readings, one after the other.
cmd="${cmd//"$bs"//} ; ${cmd//"$bs"/}"

# 3. Look at every place where git or gh is called.
call='(^|[^a-z0-9_.-])(git|gh)(\.exe)?[[:space:]]+([^;|&()<>]*)'
rest=$cmd
while [[ $rest =~ $call ]]; do
  found=${BASH_REMATCH[0]}
  tool=${BASH_REMATCH[2]}
  read -r -a w <<< "${BASH_REMATCH[4]}"
  rest=${rest#*"$found"}
  [ "${w[0]}" = "--no-pager" ] && w=("${w[@]:1}")
  a=${w[0]:-} b=${w[1]:-} n=${#w[@]}

  if [ "$tool" = git ]; then
    case "$a" in
      ""|status|diff|log|show|blame|shortlog|describe|rev-parse|merge-base|ls-files|ls-tree|cat-file|grep|help|version|--version) ;;
      branch)
        for x in "${w[@]:1}"; do
          case "$x" in --list|--show-current|-a|--all|-r|--remotes|-v|-vv) ;; *) block "'git branch $x' can change a branch." ;; esac
        done ;;
      remote)   { [ "$n" = 1 ] || [ "$b" = -v ]; } || block "'git remote $b' is not allowed." ;;
      worktree) [ "$b" = list ] || block "'git worktree $b' is not allowed." ;;
      stash)    [ "$b" = list ] || block "'git stash' is not allowed." ;;
      *) block "'git $a' is not allowed." ;;
    esac
    for x in "${w[@]:1}"; do
      case "$x" in --output|--output=*|--ext-diff|--open-files-in-pager*) block "'git $a $x' can write or start a program." ;; esac
    done
  else
    case "$a $b" in
      " "|"--version "|"help "*|"auth status"|"pr view"|"pr list"|"pr diff"|"pr checks"|"pr status"|"run view"|"run list"|"run watch"|"issue view"|"issue list"|"repo view"|"workflow list"|"workflow view") ;;
      *) block "'gh $a $b' is not allowed." ;;
    esac
  fi
done
exit 0
