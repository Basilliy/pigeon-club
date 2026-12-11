"""Незалежна реалізація правил плану (кроки 2-5, 13) для перевірки чисел. Не код застосунку."""
import re, json, math
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from fractions import Fraction

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
LO, HI = -62135596800000000, 253402300799999999

def us(s):
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d+))?(Z|[+-]\d\d:\d\d)?", s)
    assert m, s
    y, mo, d, h, mi, se = (int(m.group(i)) for i in range(1, 7))
    frac = (m.group(7) or "")[:6].ljust(6, "0")
    dt = datetime(y, mo, d, h, mi, se, tzinfo=timezone.utc)
    v = (dt - EPOCH) // timedelta(microseconds=1) + int(frac)
    z = m.group(8)
    if z and z != "Z":
        sign = 1 if z[0] == "+" else -1
        v -= sign * (int(z[1:3]) * 3600 + int(z[4:6]) * 60) * 10**6
    return v

def fmt(v):
    dt = EPOCH + timedelta(microseconds=v)
    return dt.strftime("%Y-%m-%dT%H:%M:%S") + (("." + f"{dt.microsecond:06d}".rstrip("0")) if dt.microsecond else "") + "Z"

def true_time(clock_events, s, clock, reading="A", first_segment_check=True):
    pons = [e["seq"] for e in clock_events if e["type"] == "power_on"]
    lo = max([p for p in pons if p < s], default=None)
    hi = min([p for p in pons if p > s], default=None)
    checks = [e for e in clock_events if e["type"] == "clock_check"
              and (lo is None or e["seq"] > lo) and (hi is None or e["seq"] < hi)]
    after = [c for c in checks if c["seq"] > s]
    before = [c for c in checks if c["seq"] < s]
    if lo is None and not first_segment_check:
        return ("known", clock, "first_segment", None)
    c = None
    if after:
        c = min(after, key=lambda c: c["seq"]); basis = "check_after"
    elif before:
        c = max(before, key=lambda c: c["seq"]); basis = "check_before"
        if reading == "B":
            return ("known", clock, "check_before_B", c["seq"])
    if c is not None:
        m = clock + (us(c["true_time"]) - us(c["clock"]))
        if not (LO <= m <= HI):
            return ("unknown", "time_out_of_range")
        return ("known", m, basis, c["seq"])
    if lo is None:
        return ("known", clock, "first_segment", None)
    return ("unknown", "no_check_in_segment")

def classes(repl):
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for a, b in repl:
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    return find, parent

def class_of(repl, ring):
    find, parent = classes(repl)
    r = find(ring)
    return frozenset([x for x in list(parent) if find(x) == r] + [ring])

def compute_race(race, timer_events, repl, reading="A", a3="A", first_segment_check=True):
    find, _ = classes(repl)
    release = us(race["release_at"])
    anomalies = []
    entries, seen = [], set()
    for en in race["entries"]:
        if en["ring"] in seen:
            anomalies.append(("duplicate_entry_ring", en["ring"])); continue
        seen.add(en["ring"]); entries.append(en)
    arrivals = [e for e in timer_events if e["type"] == "arrival" and e.get("race_id") == race["race_id"] and e.get("ring") is not None]
    by_timer = {}
    for e in timer_events:
        if e["type"] in ("power_on", "clock_check"):
            by_timer.setdefault(e["timer_id"], []).append(e)
    out = []
    entry_rings = {en["ring"] for en in entries}
    for en in entries:
        res = {"ring": en["ring"], "loft_id": en["loft_id"]}
        dist = race["distances_m"].get(en["loft_id"])
        if dist is None or Decimal(str(dist)) <= 0:
            res["status"] = "no_distance"; out.append(res); continue
        cands = [a for a in arrivals if a["ring"] == en["ring"] or (a["ring"] not in entry_rings and find(a["ring"]) == find(en["ring"]))]
        if not cands:
            res["status"] = "no_arrival"; out.append(res); continue
        tts = [(a, true_time(by_timer.get(a["timer_id"], []), a["seq"], us(a["clock"]), reading, first_segment_check)) for a in cands]
        elig = [(t[1], a["timer_id"], a["seq"], a, t) for a, t in tts if t[0] == "known" and t[1] > release]
        unknown = [a for a, t in tts if t[0] == "unknown"]
        if elig:
            elig.sort(key=lambda x: (x[0], x[1], x[2]))
            m, tid, seq, a, t = elig[0]
            doubtful = any(not (u["timer_id"] == tid and u["seq"] > seq) for u in unknown)
            if a3 == "B" and doubtful:
                res["status"] = "clock_unknown_first"; out.append(res); continue
            flight = m - release
            res.update(status="finished", arrival_ring=a["ring"], timer_id=tid, seq=seq, arrived_at=m, basis=t[2],
                       flight_us=flight, speed=Fraction(Decimal(str(dist))) * 60_000_000 / flight, doubtful=doubtful)
        elif unknown:
            res["status"] = "clock_unknown"
        else:
            res["status"] = "only_before_release"
        out.append(res)
    # rule 11
    segs = set()
    for a in arrivals:
        evs = by_timer.get(a["timer_id"], [])
        pons = [e["seq"] for e in evs if e["type"] == "power_on"]
        lo = max([p for p in pons if p < a["seq"]], default=None)
        hi = min([p for p in pons if p > a["seq"]], default=None)
        offs = {us(c["true_time"]) - us(c["clock"]) for c in evs if c["type"] == "clock_check" and (lo is None or c["seq"] > lo) and (hi is None or c["seq"] < hi)}
        if len(offs) >= 2: segs.add((a["timer_id"], lo))
    anomalies += [("inconsistent_clock_checks",) + s for s in sorted(segs, key=str)]
    return out, anomalies

def token(speed):
    c = math.floor(speed * 100 + Fraction(1, 2))
    return f"{c // 100}.{c % 100:02d}"

def to_protocol(out):
    fin = [r for r in out if r["status"] == "finished"]
    fin.sort(key=lambda r: (-r["speed"], r["ring"].encode()))
    return [{"ring": r["ring"], "speed_m_per_min": token(r["speed"])} for r in fin]

def split(events):
    races = {e["race_id"]: e for e in reversed(events) if e["type"] == "race"}  # перша виграє
    timer = {}
    for e in events:
        if e["type"] in ("arrival", "power_on", "clock_check"):
            timer.setdefault((e["timer_id"], e["seq"]), e)
    repl = {(e["old_ring"], e["new_ring"]) for e in events if e["type"] == "ring_replaced"}
    return races, list(timer.values()), repl

def results(events, race_id, **kw):
    races, timer, repl = split(events)
    if race_id not in races: return None
    out, an = compute_race(races[race_id], timer, repl, **kw)
    return to_protocol(out)

def gen_season(season, reading="A"):
    """Генератор кроку 11: з правди виводить clock. reading='B' — суддя виставляє годинник під час звірки."""
    evs = []
    for r in season["races"]:
        evs.append((dict(r, type="race"), False))
    for rr in season["ring_replacements"]:
        evs.append(({"type": "ring_replaced", "old_ring": rr["old_ring"], "new_ring": rr["new_ring"]}, rr["late"]))
    for t in season["timers"]:
        off = 0   # clock = true + off
        prev = None
        for i, el in enumerate(t["timeline"], 1):
            tr = us(el["true"])
            assert prev is None or tr >= prev, "timeline_not_sorted"
            prev = tr
            if el["kind"] == "power_on":
                off = us(el["reset_to"]) - tr
                e = {"type": "power_on", "timer_id": t["timer_id"], "seq": i, "clock": fmt(tr + off)}
            elif el["kind"] == "clock_check":
                e = {"type": "clock_check", "timer_id": t["timer_id"], "seq": i, "clock": fmt(tr + off), "true_time": el["true"]}
                if reading == "B": off = 0
            else:
                e = {"type": "arrival", "timer_id": t["timer_id"], "seq": i, "race_id": el["race_id"], "ring": el["ring"], "clock": fmt(tr + off)}
            evs.append((e, t["silent"]))
    return evs
