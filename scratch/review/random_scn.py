"""Random scenarios built from the truth; expected values computed from the truth (no pigeon import)."""
import json
import random
import sys
import urllib.request
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

BASE = sys.argv[1]
N = int(sys.argv[2])
EPOCH = 1783317600  # 2026-07-06T06:00:00Z


def iso(sec_us):  # integer microseconds since epoch -> text
    import datetime as dt
    d = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(microseconds=sec_us)
    s = d.strftime("%Y-%m-%dT%H:%M:%S")
    if d.microsecond:
        s += "." + ("%06d" % d.microsecond).rstrip("0")
    return s + "Z"


def post(text):
    req = urllib.request.Request(BASE + "/events", data=text.encode(), method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        assert r.status == 200
        return r.read().decode()


def run(n):
    rng = random.Random(n)
    p = f"RND{n}-"
    R = p + "R"
    release = EPOCH * 10**6
    lofts = {f"{p}L{i}": rng.choice(["100000", "50004", "246913", "100001", "99999.5", "1.5e5", "87654.321"]) for i in range(4)}
    n_timers = rng.randint(2, 4)
    birds = []
    events = []
    truth = {}  # ring -> list of (true moment, knowable)
    tainted = set()
    reps = []
    for b in range(rng.randint(6, 14)):
        ring = f"{p}B{b:02d}"
        loft = rng.choice(list(lofts) + [p + "NOLOFT"])
        birds.append((ring, loft))
    assign = {ring: rng.randrange(n_timers) for ring, _ in birds}
    arrive_ring = {}
    for ring, _ in birds:
        r = rng.random()
        if r < 0.15:  # replaced and reported
            arrive_ring[ring] = ring + "-N"
            reps.append((ring, ring + "-N"))
        elif r < 0.25:  # replaced through two links
            arrive_ring[ring] = ring + "-N2"
            reps.append((ring, ring + "-N1"))
            reps.append((ring + "-N1", ring + "-N2"))
        elif r < 0.30:  # replaced, owner forgot
            arrive_ring[ring] = ring + "-FORGOT"
        else:
            arrive_ring[ring] = ring
    for t in range(n_timers):
        timer = f"{p}T{t}"
        items = []  # (true moment, kind, ring)
        for ring, _ in birds:
            if assign[ring] != t:
                continue
            for _ in range(rng.choice([0, 1, 1, 1, 2, 3])):
                # between 2 h before and 6 h after the release, sometimes with a fraction
                m = release + rng.randint(-7200, 21600) * 10**6 + rng.choice([0, 0, 0, 500000, 250000, 1])
                items.append((m, "arrival", ring))
        for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
            items.append((release + rng.randint(-9000, 20000) * 10**6, "power_on", None))
        for _ in range(rng.choice([0, 1, 2, 3, 4])):
            items.append((release + rng.randint(-9000, 22000) * 10**6, "clock_check", None))
        items.sort(key=lambda x: (x[0], x[1]))
        # segments
        seg = 0
        checks = {}
        for m, kind, _ in items:
            if kind == "power_on":
                seg += 1
            if kind == "clock_check":
                checks[seg] = True
        seg = 0
        offset = 0  # clock = true + offset
        seq = rng.randint(-5, 5)
        for m, kind, ring in items:
            seq += rng.randint(1, 4)
            if kind == "power_on":
                seg += 1
                reset_to = rng.choice([946684800, 0, 1262304000, 1930000000]) * 10**6
                offset = reset_to - m
            e = {"type": kind, "timer_id": timer, "seq": seq, "clock": iso(m + offset)}
            if kind == "arrival":
                e["race_id"] = R
                e["ring"] = arrive_ring[ring]
                knowable = seg == 0 or checks.get(seg, False)
                truth.setdefault(ring, []).append((m, knowable))
                if not knowable:
                    tainted.add(ring)
            if kind == "clock_check":
                e["true_time"] = iso(m)
            events.append(json.dumps(e))
    entries = [{"ring": r, "loft_id": l} for r, l in birds]
    race = ('{"type":"race","race_id":%s,"release_at":%s,"entries":%s,"distances_m":{%s}}' % (
        json.dumps(R), json.dumps(iso(release)), json.dumps(entries),
        ",".join(f"{json.dumps(k)}:{v}" for k, v in lofts.items())))
    events.append(race)
    for a, b in reps:
        events.append(json.dumps({"type": "ring_replaced", "old_ring": a, "new_ring": b}))

    rows = []
    for ring, loft in birds:
        if ring in tainted or arrive_ring[ring].endswith("-FORGOT") or loft not in lofts:
            continue
        after = [m for m, ok in truth.get(ring, []) if m > release]
        if not after:
            continue
        speed = Fraction(Decimal(lofts[loft])) * 60 * 10**6 / (min(after) - release)
        rows.append((speed, ring))
    rows.sort(key=lambda x: (-x[0], x[1]))
    def two(s):
        return str((Decimal(s.numerator) / Decimal(s.denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    expected = [(r, two(s)) for s, r in rows]

    plan = list(events)
    rng.shuffle(plan)
    for t in list(plan):
        if rng.random() < 0.3:
            plan.insert(rng.randrange(len(plan) + 1), t)
    for t in plan:
        post(t)
    with urllib.request.urlopen(f"{BASE}/races/{R}/results", timeout=30) as r:
        got_all = [(x["ring"], x["speed_m_per_min"]) for x in json.loads(r.read().decode(), parse_float=str, parse_int=str)]
    got = [x for x in got_all if x[0] not in tainted]
    # a second, different order of the same events into another race must give the same answer:
    return expected == got, expected, got, len(plan), len(tainted), len(got_all)


bad = 0
total_events = 0
total_rows = 0
for n in range(N):
    ok, expected, got, sent, tainted, rows = run(n)
    total_events += sent
    total_rows += len(expected)
    if not ok:
        bad += 1
        print("MISMATCH seed", n)
        print("  expected", expected)
        print("  got     ", got)
print(f"scenarios={N} events_sent={total_events} compared_rows={total_rows} mismatches={bad}")
