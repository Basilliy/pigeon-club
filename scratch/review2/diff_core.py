"""Differential and oracle test of compute_race / season_reliability.

Three implementations on the same random inputs:
  OLD  - pigeon.core of commit e1c4c57 (before the fixes), loaded from /w/old
  NEW  - pigeon.core of HEAD, loaded from /w/new
  MINE - the reviewer's own implementation of plan step 2/3/4 rules, written from the plan text
"""
import importlib, random, sys
from fractions import Fraction
from decimal import Decimal

def load(root):
    for k in [k for k in sys.modules if k == "pigeon" or k.startswith("pigeon.")]:
        del sys.modules[k]
    sys.path.insert(0, root)
    try:
        race = importlib.import_module("pigeon.core.race")
        season = importlib.import_module("pigeon.core.season")
        model = importlib.import_module("pigeon.core.model")
        return race, season, model
    finally:
        sys.path.remove(root)

OLD = load("/w/old"); NEW = load("/w/new")
assert OLD[0].__file__.startswith("/w/old") and NEW[0].__file__.startswith("/w/new")
MIN_US, MAX_US = -62135596800000000, 253402300799999999

# ---------- MINE: written from docs/02-plan.md, steps 2, 3, 4 ----------
def my_class(reps, ring):
    cls = {ring}
    changed = True
    while changed:
        changed = False
        for a, b in reps:
            if (a in cls) != (b in cls):
                cls |= {a, b}; changed = True
    return frozenset(cls)

def my_true_time(timer_events, seq, clock):
    pons = sorted(e["seq"] for e in timer_events if e["type"] == "power_on")
    lower = max([p for p in pons if p < seq], default=None)
    upper = min([p for p in pons if p > seq], default=None)
    checks = [e for e in timer_events if e["type"] == "clock_check"
              and (lower is None or e["seq"] > lower) and (upper is None or e["seq"] < upper)]
    after = sorted([c for c in checks if c["seq"] > seq], key=lambda c: c["seq"])
    before = sorted([c for c in checks if c["seq"] < seq], key=lambda c: -c["seq"])
    if after:
        m, basis = clock + after[0]["true_time"] - after[0]["clock"], "check_after"
    elif before:
        m, basis = clock + before[0]["true_time"] - before[0]["clock"], "check_before"
    elif lower is None:
        m, basis = clock, "first_segment"
    else:
        return None, lower, checks
    if not MIN_US <= m <= MAX_US:
        return None, lower, checks
    return (m, basis), lower, checks

def my_meters(text):
    if text is None or len(text) > 100:
        return None
    v = Fraction(Decimal(text))
    if v <= 0 or v < Fraction(1, 10**30) or v >= 10**30:
        return None
    return v

def my_race(race, events, reps):
    out, anomalies, seen = [], [], []
    entry_rings = {r for r, _ in race["entries"]}
    arrivals = [e for e in events if e["type"] == "arrival" and e.get("race_id") == race["race_id"] and e.get("ring")]
    for ring, loft in race["entries"]:
        if ring in seen:
            anomalies.append(("duplicate_entry_ring", ring, None, None)); continue
        seen.append(ring)
        meters = my_meters(race["distances"].get(loft))
        if meters is None:
            out.append((ring, loft, "no_distance")); continue
        cls = my_class(reps, ring)
        cands = [a for a in arrivals if a["ring"] == ring or (a["ring"] not in entry_rings and a["ring"] in cls)]
        if not cands:
            out.append((ring, loft, "no_arrival")); continue
        known, unknown = [], []
        for a in cands:
            t, _, _ = my_true_time([e for e in events if e["timer_id"] == a["timer_id"] and e["type"] != "arrival"], a["seq"], a["clock"])
            if t is None: unknown.append(a)
            elif t[0] > race["release_at"]: known.append((t[0], a["timer_id"].encode(), a["seq"], a, t[1]))
        if not known:
            out.append((ring, loft, "clock_unknown" if unknown else "only_before_release")); continue
        known.sort(key=lambda k: k[:3])
        m, _, _, a, basis = known[0]
        doubtful = any(not (u["timer_id"] == a["timer_id"] and u["seq"] > a["seq"]) for u in unknown)
        out.append((ring, loft, "finished", a["ring"], a["timer_id"], a["seq"], m, basis, m - race["release_at"],
                    meters * 60_000_000 / (m - race["release_at"]), doubtful))
    segs = set()
    for a in arrivals:
        _, lower, checks = my_true_time([e for e in events if e["timer_id"] == a["timer_id"] and e["type"] != "arrival"], a["seq"], a["clock"])
        if len({c["true_time"] - c["clock"] for c in checks}) >= 2:
            segs.add((a["timer_id"], lower))
    for tid, lower in sorted(segs, key=lambda s: (s[0].encode(), s[1] is not None, s[1] or 0)):
        anomalies.append(("inconsistent_clock_checks", None, tid, lower))
    return out, anomalies

# ---------- adapters ----------
def app_race(impl, race, events, reps):
    race_mod, _, model = impl
    r = model.Race(race["race_id"], race["release_at"], tuple(model.Entry(a, b) for a, b in race["entries"]), dict(race["distances"]))
    evs = [model.TimerEvent(e["timer_id"], e["seq"], e["type"], e.get("clock"), e.get("true_time"), e.get("race_id"), e.get("ring")) for e in events]
    o = race_mod.compute_race(r, evs, [model.RingReplacement(a, b) for a, b in reps])
    out = []
    for e in o.entries:
        if e.status == "finished":
            out.append((e.ring, e.loft_id, e.status, e.arrival_ring, e.timer_id, e.seq, e.arrived_at, e.clock_basis, e.flight_us, e.speed, e.doubtful))
        else:
            out.append((e.ring, e.loft_id, e.status))
    return out, [(a.kind, a.ring, a.timer_id, a.segment_start_seq) for a in o.anomalies]

def app_season(impl, races, events, reps):
    _, season, model = impl
    rs = [model.Race(r["race_id"], r["release_at"], tuple(model.Entry(a, b) for a, b in r["entries"]), dict(r["distances"])) for r in races]
    evs = [model.TimerEvent(e["timer_id"], e["seq"], e["type"], e.get("clock"), e.get("true_time"), e.get("race_id"), e.get("ring")) for e in events]
    return season.season_reliability(rs, evs, [model.RingReplacement(a, b) for a, b in reps])

# ---------- generator: small universes so that collisions are frequent ----------
REL = 1_780_000_000_000_000
def gen(rng):
    rings = [f"r{i}" for i in range(rng.randint(3, 12))] + ["Р-кир", "ré", "R0", "😀"]
    lofts = ["LA", "LB", "LC", "LZ"]
    dist_pool = ["100000", "1e5", "50004.5", "0", "-5", "1e30", "1e-30", "9e-31", "123456.789012345678", "0.5", "1." + "7" * 98, "1." + "7" * 99, "3e2"]
    races = []
    for k in range(rng.randint(1, 3)):
        n = rng.randint(0, 9)
        entries = [(rng.choice(rings), rng.choice(lofts)) for _ in range(n)]
        distances = {l: rng.choice(dist_pool) for l in lofts if rng.random() < 0.8}
        races.append({"race_id": f"R{k}", "release_at": REL + k * rng.choice([0, 3_600_000_000]), "entries": entries, "distances": distances})
    reps = []
    for _ in range(rng.choice([0, 0, 1, 2, 3, 5, 8])):
        reps.append((rng.choice(rings), rng.choice(rings)))  # cycles, self-loops and repeats on purpose
    events, used = [], set()
    timers = ["T1", "T2", "Tб"][: rng.randint(1, 3)]
    for _ in range(rng.randint(0, 30)):
        tid, seq = rng.choice(timers), rng.randint(-3, 25)
        if (tid, seq) in used: continue
        used.add((tid, seq))
        kind = rng.choices(["arrival", "power_on", "clock_check"], [6, 1, 2])[0]
        clock = REL + rng.choice([-3_600_000_000, 0, 1, 500_000, 3_600_000_000, 7_200_000_000, 7_200_000_000, 9_000_000_500, -800_000_000_000_000, MAX_US - 5])
        e = {"timer_id": tid, "seq": seq, "type": kind, "clock": clock}
        if kind == "power_on" and rng.random() < 0.3: e["clock"] = None
        if kind == "clock_check":
            e["true_time"] = clock + rng.choice([0, 0, 60_000_000, -60_000_000, 833_611_800_000_000, 10**17])
            if not MIN_US <= e["true_time"] <= MAX_US: e["true_time"] = clock
        if kind == "arrival":
            e["race_id"] = rng.choice(["R0", "R0", "R1", "R2", "Rx", None])
            e["ring"] = rng.choice(rings + [None, "zz"])
        events.append(e)
    return races, events, reps

def main(n):
    rng = random.Random(20261211)
    stats = {"scenarios": 0, "races": 0, "entries": 0, "finished": 0, "via_class": 0, "doubtful": 0, "anomalies": 0,
             "old_vs_new": 0, "mine_vs_new": 0, "order": 0, "season_old_vs_new": 0}
    statuses = {}
    for i in range(n):
        races, events, reps = gen(rng)
        stats["scenarios"] += 1
        for race in races:
            new = app_race(NEW, race, events, reps); old = app_race(OLD, race, events, reps); mine = my_race(race, events, reps)
            stats["races"] += 1; stats["entries"] += len(new[0]); stats["anomalies"] += len(new[1])
            for row in new[0]:
                statuses[row[2]] = statuses.get(row[2], 0) + 1
                if row[2] == "finished":
                    stats["finished"] += 1; stats["via_class"] += row[3] != row[0]; stats["doubtful"] += row[10]
            if new != old:
                stats["old_vs_new"] += 1
                if stats["old_vs_new"] <= 3: print("OLD != NEW", i, race, events, reps, old, new, sep="\n  ")
            if new != mine:
                stats["mine_vs_new"] += 1
                if stats["mine_vs_new"] <= 3: print("MINE != NEW", i, race, events, reps, mine, new, sep="\n  ")
            ev2, rp2 = events[:], reps[:] + reps[:1]
            rng.shuffle(ev2); rng.shuffle(rp2)
            if app_race(NEW, race, ev2, rp2) != new:
                stats["order"] += 1
        if app_season(NEW, races, events, reps) != app_season(OLD, races, events, reps):
            # dataclasses of two module copies never compare equal: compare their repr instead
            if repr(app_season(NEW, races, events, reps)) != repr(app_season(OLD, races, events, reps)):
                stats["season_old_vs_new"] += 1
    print(stats); print(statuses)

main(int(sys.argv[1]))
