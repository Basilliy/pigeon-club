#!/bin/sh
# usage: mutate.sh <name> <file> <old> <new> <pytest args...>
# Copies HEAD sources (/tmp/review2/new) to /tmp/review2/mut, applies ONE textual mutation there, runs tests in the review image.
name=$1; file=$2; old=$3; new=$4; shift 4
rm -rf /tmp/review2/mut/*; cp -r /tmp/review2/new/pigeon /tmp/review2/new/tests /tmp/review2/mut/
python3 -I - "$file" "$old" "$new" <<'PY' || { echo "MUT $name: PATTERN NOT FOUND"; exit 0; }
import sys
f, old, new = sys.argv[1:4]
p = "/tmp/review2/mut/" + f
s = open(p).read()
if s.count(old) != 1:
    print("count =", s.count(old)); sys.exit(1)
open(p, "w").write(s.replace(old, new))
PY
chmod -R a+rX /tmp/review2/mut
cd /home/claude/pigeon-club && . /tmp/review2/env.sh
out=$(docker compose --profile test run --rm -T -v /tmp/review2/mut/pigeon:/srv/pigeon:ro -v /tmp/review2/mut/tests:/srv/tests:ro tests pytest -q -x -p no:cacheprovider "$@" 2>&1 | tail -4 | tr '\n' ' ')
case "$out" in *failed*|*error*) echo "MUT $name: KILLED  ($(echo "$out" | grep -oE 'FAILED [^ ]+|ERROR [^ ]+' | head -1))";; *) echo "MUT $name: SURVIVED  [$out]";; esac
