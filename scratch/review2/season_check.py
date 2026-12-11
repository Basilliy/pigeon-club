"""Expected results of simulator/season.json recomputed from the TRUE moments of the file (no pigeon/simulator import)."""
import json
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
s = json.load(open("/home/claude/pigeon-club/simulator/season.json"))
print("keys:", list(s))
P = lambda t: datetime.fromisoformat(t)
classes = {}
def find(x):
    while classes.get(x, x) != x: x = classes[x]
    return x
for r in s["ring_replacements"]:
    classes[find(r["old_ring"])] = find(r["new_ring"])
arr = []  # race, ring, true, knowable
for t in s["timers"]:
    seg = 0; has = {}
    for it in t["timeline"]:
        if it["kind"] == "power_on": seg += 1
        if it["kind"] == "clock_check": has[seg] = True
    seg = 0
    for it in t["timeline"]:
        if it["kind"] == "power_on": seg += 1
        if it["kind"] == "arrival":
            arr.append((it.get("race_id"), it.get("ring"), P(it["true"]), seg == 0 or has.get(seg, False), t["timer_id"]))
ok = True
for race in s["races"]:
    rel = P(race["release_at"]); rows = []; notes = []
    entry_rings = {e["ring"] for e in race["entries"]}
    for e in race["entries"]:
        d = race["distances_m"].get(e["loft_id"])
        cand = [a for a in arr if a[0] == race["race_id"] and a[1] is not None and (a[1] == e["ring"] or (a[1] not in entry_rings and find(a[1]) == find(e["ring"])))]
        good = [a[2] for a in cand if a[3] and a[2] > rel]
        unknown = [a for a in cand if not a[3]]
        if unknown: notes.append((e["ring"], "has arrivals with unknowable clock", [(a[4], a[2].isoformat()) for a in unknown], "knowable after release:", len(good)))
        if d is None or not good: continue
        secs = Fraction((min(good) - rel).total_seconds()).limit_denominator(10**6)
        sp = Fraction(Decimal(str(d))) * 60 / secs
        rows.append((sp, e["ring"]))
    rows.sort(key=lambda x: (-x[0], x[1]))
    mine = [{"ring": r, "speed_m_per_min": str((Decimal(sp.numerator) / Decimal(sp.denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))} for sp, r in rows]
    theirs = [{"ring": r["ring"], "speed_m_per_min": str(Decimal(str(r["speed_m_per_min"])).quantize(Decimal("0.01")))} for r in s["expected_results"][race["race_id"]]]
    same = mine == theirs
    ok &= same
    print(race["race_id"], "rows", len(mine), "SAME" if same else "DIFFERENT")
    if not same:
        print("  mine  ", mine); print("  theirs", theirs)
    for n in notes: print("   note:", n)
print("expected_notes:", json.dumps(s.get("expected_notes"), ensure_ascii=False)[:1500])
print("ALL SAME" if ok else "DIFFERENCES")
