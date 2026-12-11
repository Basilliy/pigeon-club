"""Independent scenario of the reviewer. Does not import pigeon/ or simulator/.

Truth first: each timer has a timeline of TRUE moments. The clock shown by the timer is derived
from the truth (correct before the first power_on; after a power_on it restarts from a reset value
and runs at the right speed; a clock_check reports clock and true_time and does not change the
clock). Expected results are computed from the TRUTH, not by inverting the clock.
"""
import json
import random
import sys
import threading
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:18081"
UTC = timezone.utc


def T(s):  # "2026-07-05T06:00:00" -> aware datetime
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


def iso(d, style=0):
    if style == 1:  # +03:00 spelling of the same instant
        z = d.astimezone(timezone(timedelta(hours=3)))
        s = z.strftime("%Y-%m-%dT%H:%M:%S")
        if z.microsecond:
            s += ("%.6f" % (z.microsecond / 1e6))[1:].rstrip("0")
        return s + "+03:00"
    s = d.strftime("%Y-%m-%dT%H:%M:%S")
    if d.microsecond:
        s += ("%06d" % d.microsecond).rstrip("0").join([".", ""])
    return s + "Z"


def build(p):
    """Returns (events, expected) for the prefix p. All ids carry the prefix."""
    R = p + "RACE"
    release = T("2026-07-05T06:00:00")
    ring = lambda n: f"{p}UA-{n}"
    loft = lambda n: f"{p}L{n}"
    dist = {loft(1): "100000", loft(2): "123456.789", loft(3): "50004", loft(4): "1e5",
            loft(5): "0", loft(6): "250000.5", loft(8): "100001"}
    # entries: ring -> loft
    entries = [
        (ring("01"), loft(1)),   # plain, first segment
        (ring("02"), loft(1)),   # arrival before release + after release + repeated entry later
        (ring("03"), loft(2)),   # timer after power_on, check AFTER the arrival
        (ring("04"), loft(2)),   # same timer, arrival after the check
        (ring("05"), loft(3)),   # power_on without any check: unknown -> absent
        (ring("06"), loft(3)),   # second segment has no check (absent), see 07
        (ring("07"), loft(3)),   # third segment has two checks, exact half 312.525 -> 312.53
        (ring("08"), loft(4)),   # ring replaced twice: arrives as ring 08b
        (ring("09"), loft(4)),   # only arrivals before the release -> absent
        (ring("10"), loft(4)),   # arrival carries another race_id -> absent
        (ring("11"), loft(5)),   # distance 0 -> absent
        (ring("12"), loft(7)),   # no distance for the loft -> absent
        (ring("13"), loft(6)),   # fractional seconds and fractional metres
        (ring("14"), loft(1)),   # tie with 15 on exact speed: order by ring
        (ring("15"), loft(4)),   # 1e5 == 100000
        (ring("16"), loft(8)),   # 100001 m / 4000 s = 1500.015 exactly -> 1500.02
        (ring("17"), loft(1)),   # never arrives -> absent
        (ring("18"), loft(1)),   # replaced ring, but the replacement is never sent -> absent
        (ring("19"), loft(1)),   # clock after reset is in the FUTURE (2031), check before arrival
        (ring("20"), loft(1)),   # two timers saw the bird; the earlier true moment wins
    ]
    # truth: timer -> list of (kind, true moment, extra)
    timers = {
        p + "T1": [  # never loses power
            ("arrival", T("2026-07-04T18:00:00"), dict(race=R, ring=ring("02"))),      # before release
            ("arrival", T("2026-07-05T05:59:59"), dict(race=R, ring=ring("09"))),      # before release
            ("arrival", T("2026-07-05T06:00:00"), dict(race=R, ring=ring("09"))),      # exactly at release
            ("arrival", T("2026-07-05T06:51:12"), dict(race=R, ring=ring("01"))),      # 3072 s
            ("arrival", T("2026-07-05T06:55:00"), dict(race=R, ring=ring("01"))),      # second entry
            ("arrival", T("2026-07-05T07:20:00"), dict(race=R, ring=ring("02"))),      # 4800 s
            ("arrival", T("2026-07-05T07:21:00"), dict(race=R, ring=p + "UA-STRANGER")),  # not entered
            ("arrival", T("2026-07-05T07:30:00"), dict(race=p + "OTHER", ring=ring("10"))),
            ("arrival", T("2026-07-05T07:40:00"), dict(race=R, ring=ring("08") + "b")),   # 6000 s
            ("arrival", T("2026-07-05T07:06:40"), dict(race=R, ring=ring("14"))),      # 4000 s (later in seq, earlier in time is illegal)
        ],
        p + "T2": [  # one power cut, one check after the first arrival
            ("power_on", T("2026-07-05T05:00:00"), dict(reset=T("2000-01-01T00:00:00"))),
            ("arrival", T("2026-07-05T07:30:00"), dict(race=R, ring=ring("03"))),      # 5400 s
            ("clock_check", T("2026-07-05T07:50:00"), {}),
            ("arrival", T("2026-07-05T08:00:00"), dict(race=R, ring=ring("04"))),      # 7200 s
        ],
        p + "T3": [  # power cut without check, then another one with two checks
            ("arrival", T("2026-07-05T05:30:00"), dict(race=R, ring=ring("07"))),      # before release
            ("power_on", T("2026-07-05T06:10:00"), dict(reset=T("1970-01-01T00:00:00"))),
            ("arrival", T("2026-07-05T07:00:00"), dict(race=R, ring=ring("06"))),      # unknown
            ("power_on", T("2026-07-05T07:30:00"), dict(reset=T("1999-12-31T23:00:00"))),
            ("clock_check", T("2026-07-05T08:00:00"), {}),
            ("arrival", T("2026-07-05T08:40:00"), dict(race=R, ring=ring("07"))),      # 9600 s
            ("clock_check", T("2026-07-05T09:00:00"), {}),
        ],
        p + "T4": [  # power cut, never checked
            ("power_on", T("2026-07-05T04:00:00"), dict(reset=T("2010-01-01T00:00:00"))),
            ("arrival", T("2026-07-05T07:00:00"), dict(race=R, ring=ring("05"))),
        ],
        p + "T5": [
            ("arrival", T("2026-07-05T07:12:30.500000"), dict(race=R, ring=ring("13"))),  # 4350.5 s
            ("arrival", T("2026-07-05T07:06:40"), dict(race=R, ring=ring("15"))),      # 4000 s
            ("arrival", T("2026-07-05T07:06:40"), dict(race=R, ring=ring("16"))),      # 4000 s
            ("arrival", T("2026-07-05T07:00:00"), dict(race=R, ring=ring("11"))),
            ("arrival", T("2026-07-05T07:00:00"), dict(race=R, ring=ring("12"))),
            ("arrival", T("2026-07-05T07:00:00"), dict(race=R, ring=ring("18") + "-NEW")),
            ("arrival", T("2026-07-05T09:00:00"), dict(race=R, ring=ring("20"))),      # later
        ],
        p + "T6": [  # reset into the future; check before the arrivals
            ("power_on", T("2026-07-05T03:00:00"), dict(reset=T("2031-03-01T12:00:00"))),
            ("clock_check", T("2026-07-05T05:00:00"), {}),
            ("arrival", T("2026-07-05T08:00:00"), dict(race=R, ring=ring("19"))),      # 7200 s
            ("arrival", T("2026-07-05T08:20:00"), dict(race=R, ring=ring("20"))),      # 8400 s, earlier than T5
        ],
    }
    # T1 truth must be sorted by time for seq to grow with time
    events = []
    truth_arrivals = []  # (race, ring, true moment, knowable)
    for timer_id, line in timers.items():
        line = sorted(line, key=lambda x: x[1]) if timer_id.endswith("T1") or timer_id.endswith("T5") else line
        assert all(a[1] <= b[1] for a, b in zip(line, line[1:])), timer_id
        # which segments have a check
        seg = 0
        seg_has_check = {}
        for kind, t, extra in line:
            if kind == "power_on":
                seg += 1
            if kind == "clock_check":
                seg_has_check[seg] = True
        seg = 0
        reset = None
        for i, (kind, t, extra) in enumerate(line):
            seq = 10 * (i + 1) + (3 if timer_id.endswith("T2") else 0)
            if kind == "power_on":
                seg += 1
                reset = (t, extra["reset"])
            clock = t if reset is None else reset[1] + (t - reset[0])
            e = {"type": kind, "timer_id": timer_id, "seq": seq, "clock": iso(clock, style=i % 2)}
            if kind == "arrival":
                e["race_id"], e["ring"] = extra["race"], extra["ring"]
                knowable = seg == 0 or seg_has_check.get(seg, False)
                truth_arrivals.append((extra["race"], extra["ring"], t, knowable))
            if kind == "clock_check":
                e["true_time"] = iso(t, style=(i + 1) % 2)
            events.append(e)
    race_entries = [{"ring": r, "loft_id": l} for r, l in entries]
    race_entries.append({"ring": ring("02"), "loft_id": loft(6)})  # repeated ring: first entry stands
    # raw JSON text for the race so that 1e5 and 250000.5 stay as written
    race_text = ('{"type":"race","race_id":%s,"release_at":"2026-07-05T09:00:00+03:00","entries":%s,"distances_m":{%s}}'
                 % (json.dumps(R), json.dumps(race_entries),
                    ",".join(f"{json.dumps(k)}:{v}" for k, v in dist.items())))
    texts = [race_text] + [json.dumps(e) for e in events]
    texts.append(json.dumps({"type": "ring_replaced", "old_ring": ring("08"), "new_ring": ring("08") + "a"}))
    texts.append(json.dumps({"type": "ring_replaced", "old_ring": ring("08") + "a", "new_ring": ring("08") + "b"}))
    texts.append(json.dumps({"type": "ring_replaced", "old_ring": p + "X", "new_ring": p + "Y"}))  # unrelated
    classes = {ring("08"): {ring("08"), ring("08") + "a", ring("08") + "b"}}

    # expected, from the truth
    rows = []
    seen = set()
    for r, l in entries:
        if r in seen:
            continue
        seen.add(r)
        d = dist.get(l)
        if d is None or Fraction(Decimal(d)) <= 0:
            continue
        rings = classes.get(r, {r})
        after = [t for race, rg, t, ok in truth_arrivals if race == R and rg in rings and t > release and ok]
        if not after:
            continue
        secs = Fraction(int((min(after) - release) / timedelta(microseconds=1)), 10**6)
        speed = Fraction(Decimal(d)) * 60 / secs
        rows.append((speed, r))
    rows.sort(key=lambda x: (-x[0], x[1]))
    expected = [(r, str((Decimal(s.numerator) / Decimal(s.denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))
                for s, r in rows]
    return R, texts, expected


def post(text):
    req = urllib.request.Request(BASE + "/events", data=text.encode(), method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode()


def results(race_id):
    with urllib.request.urlopen(f"{BASE}/races/{race_id}/results", timeout=30) as r:
        raw = r.read().decode()
    rows = json.loads(raw, parse_float=lambda s: s, parse_int=lambda s: s)
    return raw, [(x["ring"], x["speed_m_per_min"]) for x in rows]


def main():
    R, texts, expected = build("RV0-")
    print("events in one scenario:", len(texts))
    print("expected (independent):")
    for row in expected:
        print("   ", row)
    fails = 0
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    intermediate_checked = 0
    for n in range(runs):
        prefix = f"RV{n}-"
        R, texts, expected = build(prefix)
        rng = random.Random(1000 + n)
        plan = list(texts)
        rng.shuffle(plan)
        # repeats: every event again with probability 0.4, at a random later place; plus re-spelled copies
        for t in list(plan):
            if rng.random() < 0.4:
                plan.insert(rng.randrange(len(plan) + 1), t)
        statuses = {}
        if n % 4 == 3:  # parallel delivery, 8 threads, every event three times
            plan = plan * 3
            rng.shuffle(plan)
            lock = threading.Lock()
            it = iter(plan)
            def worker():
                while True:
                    with lock:
                        t = next(it, None)
                    if t is None:
                        return
                    code, body = post(t)
                    with lock:
                        statuses[body] = statuses.get(body, 0) + 1
                    assert code == 200, (code, body)
            ths = [threading.Thread(target=worker) for _ in range(8)]
            [t.start() for t in ths]
            [t.join() for t in ths]
        else:
            for i, t in enumerate(plan):
                code, body = post(t)
                statuses[body] = statuses.get(body, 0) + 1
                assert code == 200, (code, body)
                if n % 4 == 0 and i % 7 == 0:  # reading in the middle must never fail
                    try:
                        results(R)
                    except urllib.error.HTTPError as err:
                        assert err.code == 404, err.code
                    intermediate_checked += 1
        raw, got = results(R)
        ok = got == expected
        fails += not ok
        print(f"run {n:2d} prefix={prefix} sent={len(plan)} statuses={statuses} {'OK' if ok else 'MISMATCH'}")
        if not ok:
            print("   got:", got)
        # reading twice gives the same text
        assert results(R)[0] == raw
    print("intermediate reads:", intermediate_checked)
    print("RESULT:", "ALL EQUAL" if fails == 0 else f"{fails} MISMATCHES", "runs:", runs)


if __name__ == "__main__":
    main()
