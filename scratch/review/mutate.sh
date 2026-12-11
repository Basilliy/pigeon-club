#!/bin/sh
# usage: mutate.sh <name> <file> <python-regex-old> <new> <pytest args...>
# Copies the repo sources to /tmp/review/mut, applies ONE textual mutation there, runs the tests in the review image.
name=$1; file=$2; old=$3; new=$4; shift 4
rm -rf /tmp/review/mut/*; cp -r /home/claude/pigeon-club/pigeon /home/claude/pigeon-club/simulator /home/claude/pigeon-club/tests /home/claude/pigeon-club/pyproject.toml /tmp/review/mut/
python3 - "$file" "$old" "$new" <<'PY' || { echo "MUT $name: PATTERN NOT FOUND"; exit 0; }
import sys
f, old, new = sys.argv[1:4]
p = "/tmp/review/mut/" + f
s = open(p).read()
if s.count(old) != 1:
    print("count =", s.count(old)); sys.exit(1)
open(p, "w").write(s.replace(old, new))
PY
chmod -R a+rX /tmp/review/mut
out=$(/tmp/review/dc.sh --profile test run --rm -T -v /tmp/review/mut/pigeon:/srv/pigeon:ro -v /tmp/review/mut/tests:/srv/tests:ro tests pytest -q -x -p no:cacheprovider "$@" 2>&1 | tail -3 | tr '\n' ' ')
case "$out" in *failed*|*error*) echo "MUT $name: KILLED  ($(echo "$out" | grep -oE '[0-9]+ failed[^=]*' | head -1))";; *) echo "MUT $name: SURVIVED  [$out]";; esac
