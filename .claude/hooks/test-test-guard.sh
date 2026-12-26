#!/usr/bin/env bash
# Test for test-guard.sh. Run in Git Bash:  bash test-test-guard.sh
# It builds a small throw-away Git repo in a temporary folder and runs git only there.
# It never touches your project or its Git history.
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
r="$tmp/repo"
g() { git -C "$r" -c user.name=test -c user.email=test@example.com -c core.autocrlf=false "$@" >/dev/null 2>&1; }
mkdir -p "$r/backend/tests" "$r/backend/app"
cat > "$r/backend/tests/test_bay.py" <<'PY'
import pytest

def test_free_to_occupied():
    assert next_state("free", "car") == "occupied_unverified"

def test_unknown_event():
    with pytest.raises(ValueError):
        next_state("free", "x")
PY
printf 'def f():\n    assert True\n' > "$r/backend/app/logic.py"
# Expected answers kept in data: a table of rows and constants with capitals names.
cat > "$r/backend/tests/test_table.py" <<'PY'
"""A docstring with a line that looks like a constant:
NOT_A_CONSTANT = 1
"""

import pytest

ONLY_A = {"A"}
FIRST, SECOND = 1, 2

CASES = [
    (True, False, "degraded"),
    pytest.param(
        "one [",
        ONLY_A,
        id="first",
    ),
    pytest.param(
        "two",
        ONLY_A,
        id="second",
    ),
]

TEXT = """\
a line inside a long string
"""


def test_table():
    value = 1
    assert value == 1
PY
# The same assert line twice (lines 5 and 10), and one skip marker that is already on main.
cat > "$r/backend/tests/test_twice.py" <<'PY'
import pytest


def test_one():
    assert answer(1) == 200


def test_two():
    assert answer(2) is None
    assert answer(1) == 200


@pytest.mark.skip
def test_off():
    pass


ROWS = [
    (0, pytest.raises(ZeroDivisionError)),
]


@pytest.mark.parametrize(
    ("n", "expected"),
    [(1, pytest.raises(ValueError))],
)
def test_rows(n, expected):
    assert n


class TestA:
    def test_ok(self):
        assert self.a == 1
PY
g init -q && g checkout -q -b main && g add -A && g commit -q -m base && g checkout -q -b feat
original=$(cat "$r/backend/tests/test_bay.py")
t="$r/backend/tests/test_bay.py"
winpath() { if command -v cygpath >/dev/null; then cygpath -w "$1"; else echo "$1"; fi; }
json() { local p=${1//\\/\\\\}; printf '{"tool_name":"Write","tool_input":{"file_path":"%s","content":"x"}}' "$p"; }
pass=0 fail=0
result() { # $1 expected, $2 exit code, $3 name
  case $2 in 0) got=allow ;; 2) got=block ;; *) got="error $2" ;; esac
  if [ "$got" = "$1" ]; then pass=$((pass+1)); echo "ok    $got  $3"
  else fail=$((fail+1)); echo "WRONG $got (expected $1)  $3"; fi
}
hook() { # $1 expected, $2 name, $3 new content of test_bay.py, [$4 file to report]
  printf '%s\n' "$3" > "$t"
  json "${4:-$t}" | bash "$here/test-guard.sh" 2>/dev/null
  result "$1" $? "$2"
  printf '%s\n' "$original" > "$t"
}
all() { # $1 expected, $2 name   (runs --all from the repo root)
  (cd "$r" && bash "$here/test-guard.sh" --all 2>/dev/null)
  result "$1" $? "--all: $2"
}

hook allow "unchanged file"                     "$original"
hook allow "new test added"                     "$original
def test_new():
    assert 1 == 1"
hook allow "only indentation changed"           "$(printf '%s\n' "$original" | sed 's/^    assert/        assert/')"
hook allow "Windows path form"                  "$original" "$(winpath "$t")"
hook allow "Windows line endings, same content" "$(printf '%s\n' "$original" | sed 's/$/\r/')"
hook block "expected value changed"             "${original/occupied_unverified/free}"
hook block "assert line removed"                "$(printf '%s\n' "$original" | grep -v 'assert next_state')"
hook block "whole test removed"                 "$(printf '%s\n' "$original" | head -1)"
hook block "test renamed (asks to be sure)"     "${original/test_unknown_event/test_bad_event}"
hook block "pytest.raises removed"              "$(printf '%s\n' "$original" | grep -v 'pytest.raises')"
hook block "skip marker added"                  "${original/def test_free/@pytest.mark.skip
def test_free}"
hook block "xfail marker added"                 "${original/def test_unknown/@pytest.mark.xfail(reason=\"later\")
def test_unknown}"
hook block "pytest.skip() call added"           "${original/    assert next/    pytest.skip(\"later\")
    assert next}"

printf 'import pytest\n\ndef test_x():\n    assert 2 == 2\n' > "$r/backend/tests/test_new.py"
json "$r/backend/tests/test_new.py" | bash "$here/test-guard.sh" 2>/dev/null; result allow $? "a test file that is not in main yet"
printf 'def f():\n    pass\n' > "$r/backend/app/logic.py"
json "$r/backend/app/logic.py" | bash "$here/test-guard.sh" 2>/dev/null; result allow $? "assert removed in normal code (not a test file)"
printf '' | bash "$here/test-guard.sh" 2>/dev/null; result block $? "empty input"
printf '{"tool_name":"Write","tool_input":{}}' | bash "$here/test-guard.sh" 2>/dev/null; result block $? "no file path"

all allow "only new tests and normal code changed"
rm "$t"; all block "a test file was deleted (for example with a Bash command)"
printf '%s\n' "${original/occupied_unverified/free}" > "$t"; all block "a test was changed without the hook (Bash edit)"
printf '%s\n' "$original" > "$t"; all allow "everything back to normal"
(cd "$r" && TEST_GUARD_BASE=no-such-branch bash "$here/test-guard.sh" --all 2>/dev/null); result block $? "--all: base branch missing"

# The message Claude sees must name the line and the rule.
printf '%s\n' "${original/occupied_unverified/free}" > "$t"
msg=$(json "$t" | bash "$here/test-guard.sh" 2>&1)
if [[ $msg == *'occupied_unverified'* && $msg == *'ask Matthew'* ]]; then pass=$((pass+1)); echo "ok    message names the old line and the rule"
else fail=$((fail+1)); echo "WRONG message: $msg"; fi
printf '%s\n' "$original" > "$t"
tab="$r/backend/tests/test_table.py"
table=$(cat "$tab")
edit() { printf '%s\n' "$table" | sed "$1"; } # the table file with one sed edit
on_table() { # $1 expected, $2 name, $3 new content of test_table.py
  printf '%s\n' "$3" > "$tab"
  json "$tab" | bash "$here/test-guard.sh" 2>/dev/null
  result "$1" $? "table: $2"
  printf '%s\n' "$table" > "$tab"
}
on_table allow "unchanged"                        "$table"
on_table allow "a new row"                        "$(edit 's/^    (True, False, "degraded"),$/&\n    (False, False, "degraded"),/')"
on_table allow "a new constant"                   "$table
ONLY_B = {\"B\"}"
on_table allow "a local value in a test changed"  "$(edit 's/value = 1/value = 1 + 0/')"
on_table allow "a docstring line changed"         "$(edit 's/^NOT_A_CONSTANT = 1/NOT_A_CONSTANT = 2/')"
on_table block "expected value in a row changed"  "$(edit 's/"degraded"/"ok"/')"
on_table block "own line of a multi-line row"     "$(edit '0,/        ONLY_A,/s//        ONLY_B,/')"
on_table block "a row removed"                    "$(edit '/"two",/,/id="second",/d')"
on_table block "a constant changed"               "$(edit 's/^ONLY_A = .*/ONLY_A = {"B"}/')"
on_table block "one of two constants on a line"   "$(edit 's/^FIRST, SECOND = 1, 2/FIRST, SECOND = 1, 3/')"
on_table block "a long string constant changed"   "$(edit 's/^a line inside/another line inside/')"
on_table block "Windows line endings and a change" "$(edit 's/"degraded"/"ok"/' | sed 's/$/\r/')"
printf '%s\n' "$(edit 's/"degraded"/"ok"/')" > "$tab"; all block "a table was changed without the hook (Bash edit)"
printf '%s\n' "$table" > "$tab"

# Lines that stand more than once (found 25 Dec 2026).
two="$r/backend/tests/test_twice.py"
twice=$(cat "$two")
on_twice() { # $1 expected, $2 name, $3 new content of test_twice.py
  printf '%s\n' "$3" > "$two"
  json "$two" | bash "$here/test-guard.sh" 2>/dev/null
  result "$1" $? "twice: $2"
  printf '%s\n' "$twice" > "$two"
}
same_line="

def test_three():
    assert answer(1) == 200"
weakened=$(printf '%s\n' "$twice" | sed '10s/== 200/< 600/')
on_twice block "one of two equal assert lines weakened" "$weakened"
on_twice block "one of two equal assert lines deleted"  "$(printf '%s\n' "$twice" | sed '10d')"
on_twice block "one weakened, a new test has the same line" "$weakened$same_line"
on_twice block "a second equal skip marker added"       "$(printf '%s\n' "$twice" | sed 's/^def test_two/@pytest.mark.skip\n&/')"
on_twice allow "a new line equal to an existing one"    "$twice$same_line"
# Found by the reviewer, 26 Dec 2026: the new line must not take the place of the weakened one.
on_twice block "one weakened, the same line in a new test directly below" "$(printf '%s\n' "$weakened" | sed '10r '<(printf '%s\n' "$same_line"))"
on_twice block "a skip marker moved to another test"    "$(printf '%s\n' "$twice" | sed -e '13d' -e 's/^def test_two/@pytest.mark.skip\n&/')"
on_twice allow "a whole test moved"                     "$(printf '%s\n' "$twice" | sed '4,7d')

$(printf '%s\n' "$twice" | sed -n '4,5p')"
# Second review: a decorator belongs to the test below it, and a table belongs to no test.
above() { printf '%s\n' "$twice" | sed "$1r "<(printf 'def test_new():\n    pass\n\n\n'); } # a new test after line $1
on_twice allow "a new test above a skipped test"        "$(above 12)"
on_twice allow "a new test above a table with a check in it" "$(above 17)"
on_twice allow "a new test above a decorator with a check in it" "$(above 22)"
on_twice block "a skip marker now covers another test"  "$(printf '%s\n' "$twice" | sed -e '4,7d' -e '13r '<(printf 'def test_one():\n    assert answer(1) == 200\n\n\n'))"
on_twice block "a test in a class weakened, a new class has the same line" "$(printf '%s\n' "$twice" | sed '33s/== 1/> 0/')


class TestB:
    def test_ok(self):
        assert self.a == 1"

# A guard that cannot do its work must say so, not pass.
echo 'command() { [ "$2" != comm ] && builtin command "$@"; }' > "$tmp/no-comm"
json "$two" | BASH_ENV="$tmp/no-comm" bash "$here/test-guard.sh" 2>/dev/null; result block $? "a program the guard needs is missing"

# The message must tell Claude what to do first, so Matthew is asked only when it matters.
printf '%s\n' "$weakened" > "$two"
msg=$(json "$two" | bash "$here/test-guard.sh" 2>&1)
if [[ $msg == *'Put the old test back'* ]]; then pass=$((pass+1)); echo "ok    message says: put the old test back"
else fail=$((fail+1)); echo "WRONG message does not say: put the old test back"; fi
printf '%s\n' "$twice" > "$two"

echo "---"
echo "passed: $pass   wrong: $fail"
[ "$fail" = 0 ]
