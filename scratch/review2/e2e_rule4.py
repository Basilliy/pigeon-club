"""End-to-end: random events through HTTP; expected values from the reviewer's own rules (diff_core.my_race).
No pigeon import: the oracle functions are copied from diff_core.py by exec of their source text."""
import json, math, random, re, sys, urllib.request, urllib.error
from fractions import Fraction
from decimal import Decimal
from datetime import datetime, timedelta, timezone

BASE = sys.argv[1]; N = int(sys.argv[2])
src = open("/tmp/review2/diff_core.py").read()
start = src.index("# ---------- MINE"); end = src.index("# ---------- adapters")
MIN_US, MAX_US = -62135596800000000, 253402300799999999
exec(src[start:end])  # my_class, my_true_time, my_meters, my_race

def iso(us, style=0):
    d = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=us)
    if style == 1 and d.year < 9999 and d.year > 1:
        d = d.astimezone(timezone(timedelta(hours=-5, minutes=-30))); z = "-05:30"
    else:
        z = "Z" if style != 2 else "+00:00"
    s = "%04d-%02d-%02dT%02d:%02d:%02d" % (d.year, d.month, d.day, d.hour, d.minute, d.second)
    if d.microsecond:
        s += "." + ("%06d" % d.microsecond).rstrip("0")
    return s + z

def post(text):
    req = urllib.request.Request(BASE + "/events", data=text.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read().decode(), parse_float=str, parse_int=str)

def two(speed):
    h = math.floor(speed * 100 + Fraction(1, 2))
    return f"{h // 100}.{h % 100:02d}"

REL = 1_780_000_000_000_000
def gen(rng, p):
    rings = [f"{p}r{i}" for i in range(rng.randint(3, 10))] + [p + "Р-кир", p + "ré", p + "R0", p + "😀"]
    lofts = [p + "LA", p + "LB", p + "LC", p + "LZ"]
    pool = ["100000", "1e5", "100000.0", "50004.5", "0", "-5", "1e30", "1e-30", "123456.789012345678", "0.5", "1." + "7" * 98, "3E2", "312.525e2"]
    races = []
    for k in range(rng.randint(1, 3)):
        entries = [(rng.choice(rings), rng.choice(lofts)) for _ in range(rng.randint(0, 9))]
        distances = {l: rng.choice(pool) for l in lofts if rng.random() < 0.8}
        races.append({"race_id": f"{p}R{k}", "release_at": REL + k * rng.choice([0, 3_600_000_000]) + rng.choice([0, 0, 500_000]), "entries": entries, "distances": distances})
    reps = [(rng.choice(rings), rng.choice(rings)) for _ in range(rng.choice([0, 0, 1, 2, 3, 5, 8]))]
    events, used = [], set()
    timers = [p + "T1", p + "T2", p + "Tб"][: rng.randint(1, 3)]
    for _ in range(rng.randint(0, 30)):
        tid, seq = rng.choice(timers), rng.randint(-3, 25)
        if (tid, seq) in used: continue
        used.add((tid, seq))
        kind = rng.choices(["arrival", "power_on", "clock_check"], [6, 1, 2])[0]
        clock = REL + rng.choice([-3_600_000_000, 0, 1, 500_000, 3_600_000_000, 7_200_000_000, 7_200_000_000, 9_000_000_500, -800_000_000_000_000, MAX_US - REL - 5])
        e = {"timer_id": tid, "seq": seq, "type": kind, "clock": clock}
        if kind == "clock_check":
            e["true_time"] = clock + rng.choice([0, 0, 60_000_000, -60_000_000, 833_611_800_000_000, 10**17])
            if not MIN_US <= e["true_time"] <= MAX_US: e["true_time"] = clock
        if kind == "arrival":
            e["race_id"] = rng.choice([p + "R0", p + "R0", p + "R1", p + "R2", p + "Rx", None])
            e["ring"] = rng.choice(rings + [None, p + "zz"])
        events.append(e)
    return races, events, reps

def texts(rng, races, events, reps):
    out = []
    for r in races:
        out.append('{"type":"race","race_id":%s,"release_at":%s,"entries":%s,"distances_m":{%s}}' % (
            json.dumps(r["race_id"]), json.dumps(iso(r["release_at"], rng.randrange(3))),
            json.dumps([{"ring": a, "loft_id": b} for a, b in r["entries"]], ensure_ascii=rng.random() < 0.5),
            ",".join(f"{json.dumps(k)}:{v}" for k, v in r["distances"].items())))
    for e in events:
        d = {"type": e["type"], "timer_id": e["timer_id"], "seq": e["seq"], "clock": iso(e["clock"], rng.randrange(3))}
        if "true_time" in e: d["true_time"] = iso(e["true_time"], rng.randrange(3))
        if e.get("race_id") is not None: d["race_id"] = e["race_id"]
        if e.get("ring") is not None: d["ring"] = e["ring"]
        out.append(json.dumps(d, ensure_ascii=rng.random() < 0.5))
    for a, b in reps:
        out.append(json.dumps({"type": "ring_replaced", "old_ring": a, "new_ring": b}))
    return out

rng = random.Random(4242)
bad = 0; st = {"races": 0, "rows": 0, "entries": 0, "via_class": 0, "sent": 0, "non200": 0, "detail_rows": 0}
all_races = {}
for n in range(N):
    p = f"E{n}-"
    races, events, reps = gen(rng, p)
    plan = texts(rng, races, events, reps)
    plan += [t for t in plan if rng.random() < 0.3]
    rng.shuffle(plan)
    for t in plan:
        code, body = post(t); st["sent"] += 1
        if code != 200 or '"conflict"' in body:
            st["non200"] += 1; print("UNEXPECTED", code, body, t[:200])
    for r in races:
        all_races[r["race_id"]] = r["release_at"]
        out, anomalies = my_race(r, events, reps)
        fin = sorted([o for o in out if o[2] == "finished"], key=lambda o: (-o[9], o[0].encode()))
        expected = [{"ring": o[0], "speed_m_per_min": two(o[9])} for o in fin]
        got = get(f"/races/{r['race_id']}/results")
        st["races"] += 1; st["rows"] += len(expected); st["entries"] += len(out); st["via_class"] += sum(o[3] != o[0] for o in fin)
        if got != expected:
            bad += 1; print("MISMATCH results", r["race_id"], expected, got, sep="\n  ")
        det = get(f"/api/v1/races/{r['race_id']}")
        exp_det = [(o[0], o[1], "finished", o[3], o[4], str(o[5]), iso(o[6]), o[7], two(o[9]), o[10]) for o in fin] + \
                  [(o[0], o[1], o[2]) for o in out if o[2] != "finished"]
        got_det = [(e["ring"], e["loft_id"], e["status"], e["arrival_ring"], e["timer_id"], e["seq"], e["arrived_at"], e["clock_basis"], e["speed_m_per_min"], e["doubtful"])
                   if e["status"] == "finished" else (e["ring"], e["loft_id"], e["status"]) for e in det["entries"]]
        st["detail_rows"] += len(exp_det)
        exp_an = [(k, ring, tid, None if s is None else str(s)) for k, ring, tid, s in anomalies]
        got_an = [(a["kind"], a["ring"], a["timer_id"], a["segment_start_seq"]) for a in det["anomalies"]]
        if got_det != exp_det or det["release_at"] != iso(r["release_at"]) or got_an != exp_an:
            bad += 1; print("MISMATCH detail", r["race_id"], exp_det, got_det, exp_an, got_an, sep="\n  ")
# the list of races: order by the moment, then by race_id; counts from the oracle are checked above
lst = [x for x in get("/api/v1/races")["races"] if re.match(r"E\d+-", x["race_id"])]
exp_order = [rid for rid, _ in sorted(all_races.items(), key=lambda kv: (kv[1], kv[0].encode()))]
got_order = [x["race_id"] for x in lst]
print("races list order equal:", got_order == exp_order, "races in list:", len(lst), "release_at texts equal:", all(x["release_at"] == iso(all_races[x["race_id"]]) for x in lst))
print(st, "mismatches:", bad)
