#!/bin/sh
m=/tmp/review2/mutate.sh
CORE="tests/core tests/ingest"
HTTP="tests/http"
$m control-no-change pigeon/core/numbers.py "MAX_METERS_TOKEN = 100" "MAX_METERS_TOKEN = 100 " $CORE
$m meters-no-length-check pigeon/core/numbers.py "if len(token) > MAX_METERS_TOKEN:" "if False:" $CORE
$m meters-limit-101 pigeon/core/numbers.py "MAX_METERS_TOKEN = 100" "MAX_METERS_TOKEN = 101" $CORE
$m meters-limit-99 pigeon/core/numbers.py "if len(token) > MAX_METERS_TOKEN:" "if len(token) >= MAX_METERS_TOKEN:" $CORE
$m ingest-no-length-check pigeon/ingest.py "if len(meters) > MAX_METERS_TOKEN:" "if False:" $CORE
$m ingest-limit-99 pigeon/ingest.py "if len(meters) > MAX_METERS_TOKEN:" "if len(meters) >= MAX_METERS_TOKEN:" $CORE
$m ingest-no-length-check-http pigeon/ingest.py "if len(meters) > MAX_METERS_TOKEN:" "if False:" tests/http/test_events.py
$m race-distance-per-entry pigeon/core/race.py "if entry.loft_id not in distances:" "if True:" $CORE
$m race-class-ring-may-be-entry pigeon/core/race.py "if other != entry.ring and other not in seen_rings:" "if other != entry.ring:" $CORE
$m race-own-ring-not-matched pigeon/core/race.py "found = list(by_ring.get(entry.ring, ()))" "found = []" $CORE
$m race-class-not-used pigeon/core/race.py "found.extend(by_ring.get(other, ()))" "pass" $CORE
$m rings-directed pigeon/core/rings.py "            self._neighbours[r.new_ring].add(r.old_ring)
" "" $CORE
$m rings-cache-wrong-class pigeon/core/rings.py "        found = frozenset(seen)" "        found = frozenset(seen) if len(self._classes) < 1 else frozenset({ring})" $CORE
$m rings-cache-only-asked pigeon/core/rings.py "        for member in found:
            self._classes[member] = found" "        self._classes[ring] = found" $CORE
$m format-keeps-zeros pigeon/core/moments.py 'fraction = f"{d.microsecond:06d}".rstrip("0")' 'fraction = f"{d.microsecond:06d}"' $CORE
$m identifier-254 pigeon/ingest.py "if not 1 <= len(text) <= _MAX_ID_LENGTH" "if not 1 <= len(text) < _MAX_ID_LENGTH" $CORE
$m body-limit-plus-one pigeon/web.py "MAX_BODY = 1_048_576" "MAX_BODY = 1_048_577" $HTTP
$m body-limit-minus-one-stream pigeon/web.py "if size > MAX_BODY:" "if size >= MAX_BODY:" $HTTP
$m body-limit-minus-one-header pigeon/web.py "int(digits) > MAX_BODY" "int(digits) >= MAX_BODY" $HTTP
$m body-no-header-check pigeon/web.py "if declared is not None and declared.isascii() and declared.isdigit():" "if False:" $HTTP
$m body-no-stream-check pigeon/web.py "        if size > MAX_BODY:
            return None
" "" $HTTP
$m body-413-is-400 pigeon/web.py "body_too_large\"}', 413)" "body_too_large\"}', 400)" $HTTP
$m body-no-log-line pigeon/web.py '            log.warning("event_invalid status=413 reason=body_too_large")
' "" $HTTP
$m results-no-identifier-check pigeon/service.py "    if not is_identifier(race_id):  # no such race can be stored (R-5); the database is not asked
        return ServiceResponse(404, '{\"error\":\"race_not_found\"}')
" "" $HTTP
$m detail-no-identifier-check pigeon/service.py "    if not is_identifier(race_id):  # as in \`race_results\`
        return ServiceResponse(404, '{\"error\":\"race_not_found\"}')
" "" $HTTP
$m races-sorted-by-text pigeon/service.py "lines.sort(key=lambda item: item[:2])" 'lines.sort(key=lambda item: (item[2]["release_at"], item[1]))' $HTTP
$m races-not-sorted pigeon/service.py "    lines.sort(key=lambda item: item[:2])  # by the moment as an integer, not by its text (V4-8)
" "" $HTTP
# the graph of replacements rebuilt on every class_of (the cost before V4-4): only the timing tests are asked
rm -rf /tmp/review2/mut/*; cp -r /tmp/review2/new/pigeon /tmp/review2/new/tests /tmp/review2/mut/; python3 -I /tmp/review2/mut_graph.py; chmod -R a+rX /tmp/review2/mut
cd /home/claude/pigeon-club && . /tmp/review2/env.sh
echo "MUT rings-graph-per-call (-k 't4_23 or t13_12'): $(docker compose --profile test run --rm -T -v /tmp/review2/mut/pigeon:/srv/pigeon:ro -v /tmp/review2/mut/tests:/srv/tests:ro tests pytest -q -p no:cacheprovider tests/core -k 't4_23 or t13_12' 2>&1 | tail -4 | tr '\n' ' ')"
# arrivals scanned per entry (the cost before V4-5) cannot be made by one textual change; T4.24 red state is taken from the old core below
