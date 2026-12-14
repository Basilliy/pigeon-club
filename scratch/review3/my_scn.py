"""Reviewer attempt 3: hand-computed scenario. No imports from the repository.
Expected values are written by hand in EXPECTED, not computed by any code."""
import json, random, sys, urllib.request, urllib.error
from decimal import Decimal
BASE = sys.argv[1]; RUNS = int(sys.argv[2])

def post(obj):
    req = urllib.request.Request(BASE + "/events", data=json.dumps(obj).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code

def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return r.read().decode()

def events(p):
    r = lambda x: f"{p}{x}"
    return [
        {"type": "race", "race_id": r("R"), "release_at": "2026-06-01T07:00:00Z",
         "entries": [{"ring": r("A"), "loft_id": r("L1")}, {"ring": r("B"), "loft_id": r("L2")},
                     {"ring": r("C"), "loft_id": r("L1")}, {"ring": r("D"), "loft_id": r("L3")},
                     {"ring": r("E"), "loft_id": r("L2")}, {"ring": r("AA"), "loft_id": r("L1")},
                     {"ring": r("G"), "loft_id": r("L1")}, {"ring": r("H"), "loft_id": r("L2")}],
         "distances_m": {r("L1"): 60000, r("L2"): 90000.5}},
        # T1: clock never reset
        {"type": "arrival", "timer_id": r("T1"), "seq": 1, "race_id": r("R"), "ring": r("A"), "clock": "2026-06-01T07:50:00Z"},
        {"type": "arrival", "timer_id": r("T1"), "seq": 2, "race_id": r("R"), "ring": r("C"), "clock": "2026-06-01T06:59:59Z"},  # before release
        {"type": "arrival", "timer_id": r("T1"), "seq": 3, "race_id": r("R"), "ring": r("C"), "clock": "2026-06-01T08:20:00Z"},
        {"type": "arrival", "timer_id": r("T1"), "seq": 4, "race_id": r("R"), "ring": r("C"), "clock": "2026-06-01T09:00:00Z"},  # repeat entry
        {"type": "arrival", "timer_id": r("T1"), "seq": 5, "race_id": r("R"), "ring": r("AA"), "clock": "2026-06-01T07:50:00Z"},  # tie with A
        {"type": "arrival", "timer_id": r("T1"), "seq": 6, "race_id": r("R"), "ring": r("Z"), "clock": "2026-06-01T07:10:00Z"},  # not entered
        # T2: seq 3 before the outage; power_on 5; arrival 6; check 7; power_on 8; arrival 9 without check
        {"type": "arrival", "timer_id": r("T2"), "seq": 3, "race_id": r("R"), "ring": r("E2"), "clock": "2026-06-01T07:45:00Z"},
        {"type": "power_on", "timer_id": r("T2"), "seq": 5, "clock": "2000-01-01T00:00:00Z"},
        {"type": "arrival", "timer_id": r("T2"), "seq": 6, "race_id": r("R"), "ring": r("B"), "clock": "2000-01-01T00:10:00Z"},
        {"type": "clock_check", "timer_id": r("T2"), "seq": 7, "clock": "2000-01-01T00:20:00Z", "true_time": "2026-06-01T08:40:00Z"},
        {"type": "power_on", "timer_id": r("T2"), "seq": 8, "clock": "2000-01-01T00:00:00Z"},
        {"type": "arrival", "timer_id": r("T2"), "seq": 9, "race_id": r("R"), "ring": r("H"), "clock": "2000-01-01T00:05:00Z"},  # segment without check
        # T3: loft without distance
        {"type": "arrival", "timer_id": r("T3"), "seq": 1, "race_id": r("R"), "ring": r("D"), "clock": "2026-06-01T08:00:00Z"},
        {"type": "ring_replaced", "old_ring": r("E"), "new_ring": r("E2")},
        # G never arrives
    ]

# By hand: A 60000/50 = 1200; AA the same, "…A" < "…AA"; C 60000/80 = 750 (first entry after release);
# E via E2: 90000.5/45 = 2000.0111… -> 2000.01; B: true = 00:10 + (08:40 - 00:20) = 08:30 -> 90 min,
# 90000.5/90 = 1000.00555… -> 1000.01; D no distance; H unknown time; G no arrival; Z not entered.
EXPECTED = [("E", "2000.01"), ("A", "1200.00"), ("AA", "1200.00"), ("B", "1000.01"), ("C", "750.00")]

rng = random.Random(20261214)
bad = 0; sent = 0
for n in range(RUNS):
    p = f"R3-{n}-"
    ev = events(p)
    seq = ev + [rng.choice(ev) for _ in range(rng.randrange(0, 12))]
    if n == 0:
        pass  # canonical order
    elif n == 1:
        seq.reverse()
    else:
        rng.shuffle(seq)
    for e in seq:
        st = post(e); sent += 1
        if st != 200:
            bad += 1; print("POST status", st, e)
    got = json.loads(get(f"/races/{p}R/results"), parse_float=Decimal, parse_int=Decimal)
    want = [(p + ring, Decimal(s)) for ring, s in EXPECTED]
    have = [(g["ring"], g["speed_m_per_min"]) for g in got]
    if have != want or any(set(g) != {"ring", "speed_m_per_min"} for g in got):
        bad += 1; print("MISMATCH run", n, have)
print(f"runs={RUNS} events_sent={sent} bad={bad}")
print("sample:", get("/races/R3-0-R/results"))
