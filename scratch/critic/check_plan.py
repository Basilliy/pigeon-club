import json, random
from fractions import Fraction
from ref import *
fx = json.load(open('/tmp/critic/fixtures.json'))
fa, late, fa_exp, season, s_exp = fx["fa"], fx["late"], fx["fa_expected"], fx["season"], fx["season_expected"]
def norm(exp): return [{"ring": r["ring"], "speed_m_per_min": f'{r["speed_m_per_min"]:.2f}'} for r in exp]
ok = True
def chk(name, got, want):
    global ok
    good = got == want
    ok &= good
    print(("OK  " if good else "FAIL"), name, "" if good else f"\n   got  {got}\n   want {want}")

# Ф-А
for rid in ("R1", "R2", "R3"):
    chk(f"Ф-А {rid}", results(fa, rid), norm(fa_exp[rid]))
chk("Ф-А R2 після late_event", results(fa + [late], "R2"), [])
chk("Ф-А R1 після late_event", results(fa + [late], "R1"), norm(fa_exp["R1"]))
chk("Ф-А R3 після late_event", results(fa + [late], "R3"), norm(fa_exp["R3"]))
rnd = random.Random(7)
allsame = True
for _ in range(300):
    ev = fa + [rnd.choice(fa) for _ in range(rnd.randint(0, 20))]; rnd.shuffle(ev)
    allsame &= all(results(ev, r) == norm(fa_exp[r]) for r in ("R1", "R2", "R3"))
chk("Ф-А 300 перестановок із повторами", allsame, True)

# Ф-С
gen = gen_season(season)
evs = [e for e, _ in gen]
from collections import Counter
chk("Ф-С кількість подій", (len(evs), dict(Counter(e["type"] for e in evs))), (41, {"race": 4, "ring_replaced": 2, "arrival": 28, "power_on": 4, "clock_check": 3}))
chk("Ф-С пізня/основна група", (sum(1 for _, l in gen if l), sum(1 for _, l in gen if not l)), (13, 28))
for rid in s_exp:
    chk(f"Ф-С {rid}", results(evs, rid), norm(s_exp[rid]))
t2 = {e["seq"]: e for e in evs if e.get("timer_id") == "SIM-T2"}
t3 = {e["seq"]: e for e in evs if e.get("timer_id") == "SIM-T3"}
t1 = {e["seq"]: e for e in evs if e.get("timer_id") == "SIM-T1"}
chk("Т11.1", [t2[i]["clock"] for i in (1,2,3,4)] + [t2[3]["true_time"], len(t2)], ["2000-01-01T00:00:00Z","2000-01-01T00:40:00Z","2000-01-01T01:00:00Z","2000-01-01T01:10:00Z","2026-05-03T07:50:00Z",12])
chk("Т11.2", [t2[i]["clock"] for i in range(5,13)] + [t2[8]["true_time"]], ["2000-01-08T00:46:00Z","2000-01-08T01:10:00Z","2030-01-01T00:00:00Z","2030-01-01T00:05:00Z","2030-01-01T02:45:00Z","2030-01-01T03:05:00Z","2030-01-08T02:25:00Z","2030-01-08T03:05:00Z","2026-05-17T05:00:00Z"])
chk("Т11.3", [t3[i]["clock"] for i in (3,4,5,6,7,8,9,12)] + [t3[7]["true_time"]], ["2000-01-01T00:00:00Z","2000-01-01T00:30:00Z","2000-01-01T00:40:00Z","2000-01-01T00:00:00Z","2000-01-01T00:10:00Z","2000-01-01T00:20:00Z","2000-01-07T23:35:00Z","2000-01-15T00:15:00Z","2026-05-10T07:55:00Z"])
main_only = [e for e, l in gen if not l]
t117 = {"SIM-R1": [("0001","1953.13"),("0003","1333.33"),("0005","1250.00"),("0004","1000.00")],
        "SIM-R2": [("0003","1500.00"),("0001","1250.00"),("0004","1200.00")],
        "SIM-R3": [("0103","1500.00"),("0001","1200.00"),("0105","1000.00")],
        "SIM-R4": [("0103","1500.00"),("0001","1234.57"),("0105","1175.78"),("0104","1000.00")]}
for rid, want in t117.items():
    chk(f"Т11.7 {rid}", results(main_only, rid), [{"ring": "SIM-UA-26-" + a, "speed_m_per_min": b} for a, b in want])
# Т11.13 співіснування
mix = fa + evs; random.Random(3).shuffle(mix)
chk("Т11.13", all(results(mix, r) == norm(fa_exp[r]) for r in fa_exp) and all(results(mix, r) == norm(s_exp[r]) for r in s_exp), True)
# Б.3: правда -> очікувані результати незалежно (перший справжній захід після випуску за кільцем із урахуванням відомих замін)
print("\n-- Ф-С: швидкість від ПРАВДИ (перший справжній захід) проти expected_results --")
truth_birds = {"SIM-UA-26-0003": "SIM-UA-26-0103", "SIM-UA-26-0004": "SIM-UA-26-0104", "SIM-UA-26-0005": "SIM-UA-26-0105"}
for r in season["races"]:
    rel = us(r["release_at"])
    exp = {x["ring"]: f'{x["speed_m_per_min"]:.2f}' for x in s_exp[r["race_id"]]}
    for en in r["entries"]:
        rings = {en["ring"]} | {b for a, b in truth_birds.items() if a == en["ring"]} | {a for a, b in truth_birds.items() if b == en["ring"]}
        arr = sorted(us(el["true"]) for t in season["timers"] for el in t["timeline"] if el["kind"] == "arrival" and el["race_id"] == r["race_id"] and el["ring"] in rings and us(el["true"]) > rel)
        truth = token(Fraction(r["distances_m"][en["loft_id"]]) * 60_000_000 / (arr[0] - rel)) if arr else None
        if truth != exp.get(en["ring"]):
            print(f'   {r["race_id"]} {en["ring"]}: правда={truth} expected_results={exp.get(en["ring"])}')
print("\nALL OK" if ok else "\nSOME FAILED")
