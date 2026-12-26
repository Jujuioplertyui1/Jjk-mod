#!/bin/sh
# Every test, in parts that run side by side: dev/tools/test_all.sh [how many at once, 3 unless told]
# The file with all curses is the longest one, so it goes creature by creature. Fight of every pair of curses: dev/tests/together.test.mjs, on its own.
cd "$(dirname "$0")/../.." || exit 1
out=$(mktemp -d)
{
  for part in lurker ganesha latchkey slit_woman mimic flyhead shared; do echo "curses $part"; done
  ls -S dev/tests/*.test.mjs | xargs -n1 basename | sed 's/\.test\.mjs$//' | grep -v -x -e curses -e together
} | xargs -P "${1:-3}" -L 1 sh -c 'CURSE=$1 node --test --test-timeout=200000 "dev/tests/$0.test.mjs" > "'"$out"'/$0$1.txt" 2>&1'
cat "$out"/*.txt | awk '/^# pass/ {p += $3} /^# fail/ {f += $3} END {print p " pass, " f " fail"; exit f > 0}'
status=$?
for file in "$out"/*.txt; do
  if grep -q "^not ok" "$file"; then
    echo "--- $(basename "$file" .txt)"
    grep -E "^not ok|^ +error:|^ +assert|^    [+-] |test\.mjs:[0-9]+:[0-9]+\)" "$file" | cut -c1-240 | head -24
  fi
done
exit $status
