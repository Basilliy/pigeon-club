import json
from fractions import Fraction
from ref import *
fx = json.load(open('/tmp/critic/fixtures.json'))
def season_reliability(races, timer, repl):
    find, _ = classes(repl)
    birds = {}
    all_rings = {}
    for r in races:
        out, an = compute_race(r, timer, repl)
        seen_cls = set()
        for o in out:           # порядок entries після відкидання повторів
            k = find(o["ring"])
            all_rings.setdefault(k, set()).add(o["ring"])
            if k in seen_cls: continue
            seen_cls.add(k)
            birds.setdefault(k, []).append((us(r["release_at"]), r["race_id"], o["ring"], o["status"], o.get("doubtful", False)))
    rows = []
    for k, starts in birds.items():
        rings = sorted(class_of(repl, next(iter(all_rings[k]))), key=lambda s: s.encode())
        starts.sort(key=lambda s: (s[0], s[1].encode()))
        fin = sum(1 for s in starts if s[3] == "finished")
        nr = sum(1 for s in starts if s[3] in ("no_arrival", "only_before_release"))
        un = sum(1 for s in starts if s[3] in ("clock_unknown", "no_distance"))
        rows.append({"rings": rings, "starts": len(starts), "finished": fin, "not_recorded": nr, "unconfirmed": un,
                     "always_lost": len(starts) >= 2 and nr == len(starts), "races": starts})
    rows.sort(key=lambda b: (-Fraction(b["finished"], b["starts"]), -b["starts"], b["rings"][0].encode()))
    return rows
def short(rows): return [("+".join(r[-4:] for r in b["rings"]), b["starts"], b["finished"], b["not_recorded"], b["unconfirmed"], b["always_lost"]) for b in rows]
evs = [e for e, _ in gen_season(fx["season"])]
races, timer, repl = split(evs)
rl = sorted(races.values(), key=lambda r: r["race_id"])
rows = season_reliability(rl, timer, repl)
print("Т13.1:"); [print("  ", x, [s[3] + ("?" if s[4] else "") for s in b["races"]], [s[2][-4:] for s in b["races"]]) for x, b in zip(short(rows), rows)]
want = [("0001",4,4,0,0,False),("0003+0103",4,4,0,0,False),("0004+0104",4,4,0,0,False),("0007",4,4,0,0,False),("0105",2,2,0,0,False),("0006",4,3,0,1,False),("0005",2,1,1,0,False),("0002",4,0,4,0,True)]
print("Т13.1 збіг:", short(rows) == want)
repl2 = {p for p in repl if p != ("SIM-UA-26-0004", "SIM-UA-26-0104")}
rows2 = season_reliability(rl, timer, repl2)
want2 = [("0001",4,4),("0003+0103",4,4),("0007",4,4),("0105",2,2),("0104",1,1),("0006",4,3),("0004",3,2),("0005",2,1),("0002",4,0)]
print("Т13.2:", [x[:3] for x in short(rows2)]); print("Т13.2 збіг:", [x[:3] for x in short(rows2)] == want2)
# Т13.3
D1, D2 = "2026-06-01T06:00:00Z", "2026-06-08T06:00:00Z"
q1 = {"type": "race", "race_id": "Q1", "release_at": D1, "entries": [{"ring": r, "loft_id": l} for r, l in [("B-1","LA"),("B-2","LA"),("B-3","LA"),("B-4","LX"),("B-5","LA"),("B-6","LA")]], "distances_m": {"LA": 100000}}
q2 = {"type": "race", "race_id": "Q2", "release_at": D2, "entries": [{"ring": r, "loft_id": l} for r, l in [("B-1","LA"),("B-2","LA"),("B-4","LX"),("B-5","LA")]], "distances_m": {"LA": 100000}}
tm = [{"type": "power_on", "timer_id": "TQ", "seq": 1}, {"type": "arrival", "timer_id": "TQ", "seq": 2, "race_id": "Q1", "ring": "B-1", "clock": "2000-01-01T00:30:00Z"},
      {"type": "arrival", "timer_id": "TQ", "seq": 3, "race_id": "Q2", "ring": "B-1", "clock": "2000-01-01T00:40:00Z"},
      {"type": "arrival", "timer_id": "TP", "seq": 1, "race_id": "Q1", "ring": "B-5", "clock": "2026-06-01T07:20:00Z"},
      {"type": "arrival", "timer_id": "TP", "seq": 2, "race_id": "Q1", "ring": "B-6", "clock": "2026-06-01T07:20:00Z"}]
rows3 = season_reliability([q1, q2], tm, {("B-5", "B-6")})
print("Т13.3:", [(("+".join(b["rings"])), b["starts"], b["finished"], b["not_recorded"], b["unconfirmed"], b["always_lost"]) for b in rows3])
want3 = [("B-5+B-6",2,1,1,0,False),("B-1",2,0,0,2,False),("B-2",2,0,2,0,True),("B-4",2,0,0,2,False),("B-3",1,0,1,0,False)]
print("Т13.3 збіг:", [(("+".join(b["rings"])), b["starts"], b["finished"], b["not_recorded"], b["unconfirmed"], b["always_lost"]) for b in rows3] == want3)
# Т13.6, Т13.8
out, an = compute_race(races["SIM-R2"], timer, repl)
fin = to_protocol(out); rest = [(o["ring"][-4:], o["status"]) for o in out if o["status"] != "finished"]
o7 = [o for o in out if o["ring"].endswith("0007")][0]
print("Т13.6:", [f["ring"][-4:] for f in fin], rest, o7["doubtful"], fmt(o7["arrived_at"]), o7["basis"], o7["flight_us"] // 10**6)
out3, _ = compute_race(races["SIM-R3"], timer, repl); print("Т13.6 R3 0004 arrival_ring:", [o["arrival_ring"] for o in out3 if o["ring"].endswith("0004")])
print("Т13.8:", [(r["race_id"], len(compute_race(r, timer, repl)[0]), sum(1 for o in compute_race(r, timer, repl)[0] if o["status"] == "finished")) for r in rl])
