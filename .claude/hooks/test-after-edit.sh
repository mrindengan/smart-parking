#!/usr/bin/env bash
# Test for after-edit.sh. Run in Git Bash:  bash test-after-edit.sh
# It puts the dispatcher next to two fake hooks that only write down their order and return a chosen code.
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$here/after-edit.sh" "$tmp/"
log="$tmp/order.txt"
for name in format-on-save test-guard; do
  printf '#!/usr/bin/env bash\nin=$(cat)\necho "%s got:$in" >> "%s"\nexit ${CODE_%s:-0}\n' "$name" "$log" "${name//-/_}" > "$tmp/$name.sh"
done
pass=0 fail=0
check() { # $1 name, $2 format code, $3 guard code, $4 expected exit
  rm -f "$log"
  printf 'INPUT' | CODE_format_on_save=$2 CODE_test_guard=$3 bash "$tmp/after-edit.sh" 2>/dev/null; code=$?
  order=$(cut -d' ' -f1 "$log" | tr '\n' ' ')
  both=$(grep -c 'got:INPUT$' "$log")
  if [ "$code" = "$4" ] && [ "$order" = "format-on-save test-guard " ] && [ "$both" = 2 ]; then
    pass=$((pass+1)); echo "ok    exit $code  $1"
  else fail=$((fail+1)); echo "WRONG exit $code (expected $4), order: $order, got input: $both of 2  $1"; fi
}
check "both fine"                    0 0 0
check "guard stops Claude"           0 2 2
check "format warning only"          1 0 1
check "format warning + guard stop"  1 2 2
check "guard crashed: visible"       0 7 1
echo "---"
echo "passed: $pass   wrong: $fail"
[ "$fail" = 0 ]
