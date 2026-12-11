import json, random, math
from fractions import Fraction
from ref import *
fx = json.load(open('/tmp/critic/fixtures.json'))
season = fx["season"]

def speed(dist, rel, arr): return token(Fraction(dist) * 60_000_000 / (us(arr) - us(rel)))

print("=== 1. Правило плану проти «правди» за читанням А і Б (перевірка таблиці архітектора) ===")
REL = "2026-06-01T06:00:00Z"
def build(timeline, reading):
    s = {"races": [], "ring_replacements": [], "timers": [{"timer_id": "T", "silent": False, "timeline": timeline}]}
    return [e for e, _ in gen_season(s, reading)]
def case(name, timeline):
    rings = [el["ring"] for el in timeline if el["kind"] == "arrival"]
    race = {"type": "race", "race_id": "R", "release_at": REL, "entries": [{"ring": r, "loft_id": "L"} for r in rings], "distances_m": {"L": 90000}}
    truth = {el["ring"]: speed(90000, REL, el["true"]) for el in timeline if el["kind"] == "arrival"}
    for reading in "AB":
        evs = [race] + build(timeline, reading)
        got = {r["ring"]: r["speed_m_per_min"] for r in results(evs, "R")}
        bad = {k: (got.get(k), truth[k]) for k in truth if got.get(k) != truth[k]}
        out, an = compute_race(race, evs[1:], set())
        print(f"  {name}; правда за {reading}: {'усі правильні' if not bad else 'ХИБНІ (отримано, правда): ' + str(bad)}; аномалії: {an}")
arr = lambda t, r: {"kind": "arrival", "true": "2026-06-01T" + t + "Z", "race_id": "R", "ring": r}
pon = lambda t: {"kind": "power_on", "true": "2026-06-01T" + t + "Z", "reset_to": "2000-01-01T00:00:00Z"}
chk = lambda t: {"kind": "clock_check", "true": "2026-06-01T" + t + "Z"}
case("одна звірка, захід до і після", [pon("06:10:00"), arr("07:00:00", "before"), chk("07:30:00"), arr("08:00:00", "after")])
case("дві звірки, захід до першої, між, після другої", [pon("06:10:00"), arr("07:00:00", "b"), chk("07:30:00"), arr("08:00:00", "m"), chk("08:30:00"), arr("09:00:00", "a")])
case("дві звірки до заходів", [pon("06:10:00"), chk("06:30:00"), arr("08:00:00", "m"), chk("08:30:00"), arr("09:00:00", "a")])
case("перший сегмент зі звіркою (без power_on)", [arr("07:00:00", "b"), chk("07:30:00"), arr("08:00:00", "a")])
case("три звірки", [pon("06:10:00"), chk("06:30:00"), arr("07:00:00", "x"), chk("07:30:00"), arr("08:00:00", "y"), chk("08:30:00"), arr("09:00:00", "z")])

print("\n=== 2. Сезон симулятора, якщо правда — читання Б (суддя виставляє годинник) ===")
evsB = [e for e, _ in gen_season(season, "B")]
evsA = [e for e, _ in gen_season(season, "A")]
for r in season["races"]:
    a = results(evsA, r["race_id"]); b = results(evsB, r["race_id"])
    da = {x["ring"]: x["speed_m_per_min"] for x in a}; db = {x["ring"]: x["speed_m_per_min"] for x in b}
    diff = {k: (da.get(k), db.get(k)) for k in set(da) | set(db) if da.get(k) != db.get(k)}
    print(f"  {r['race_id']}: рядків {len(a)}; розбіжних (застосунок на подіях-А, застосунок на подіях-Б): {diff}")

print("\n=== 3. A-3: перший захід у сегменті без звірки, повторний у відкаліброваному ===")
tl = [pon("06:40:00"), arr("07:20:00", "X"), pon("07:45:00"), chk("07:55:00"), arr("08:05:00", "X")]
race = {"type": "race", "race_id": "R", "release_at": REL, "entries": [{"ring": "X", "loft_id": "L"}], "distances_m": {"L": 90000}}
evs = [race] + build(tl, "A")
print("  правда (перший справжній захід 07:20):", speed(90000, REL, "2026-06-01T07:20:00Z"))
print("  варіант А (план):", results(evs, "R"))
print("  варіант Б (не показувати):", results(evs, "R", a3="B"))

print("\n=== 4. A-4: звірка з ненульовим зсувом у першому сегменті (F-10 каже: годинник правильний) ===")
evs = [dict(race, entries=[{"ring": "X", "loft_id": "L"}]),
       {"type": "arrival", "timer_id": "T", "seq": 1, "race_id": "R", "ring": "X", "clock": "2026-06-01T07:30:00Z"},
       {"type": "clock_check", "timer_id": "T", "seq": 2, "clock": "2026-06-01T08:00:00Z", "true_time": "2026-06-01T08:10:00Z"}]
print("  A-4 варіант Б (план, зсув зі звірки):", results(evs, "R"))
print("  A-4 варіант А (перший сегмент завжди 0):", results(evs, "R", first_segment_check=False))

print("\n=== 5. A-12: та сама множина подій, інший порядок надходження (Т8.7) ===")
r1 = {"type": "race", "race_id": "R9", "release_at": "2026-06-01T06:00:00Z", "entries": [{"ring": "X-1", "loft_id": "LA"}, {"ring": "X-2", "loft_id": "LA"}], "distances_m": {"LA": 100000}}
r2 = dict(r1, release_at="2026-06-01T05:00:00Z")
a = {"type": "arrival", "timer_id": "TA", "seq": 1, "race_id": "R9", "ring": "X-1", "clock": "2026-06-01T05:30:00Z"}
print("  порядок r1, r2, a:", results([r1, r2, a], "R9")); print("  порядок r2, r1, a:", results([r2, r1, a], "R9"))

print("\n=== 6. Округлення: як часто точна «половина вгору» розходиться з float-еталоном ===")
rnd = random.Random(1)
N = 2_000_000
cnt = {"half": 0, "py_round_mul": 0, "py_round_div": 0, "py_round_dsm": 0, "fmt_div": 0}
ex = []
for _ in range(N):
    d = rnd.randint(50_000, 600_000); s = rnd.randint(1800, 43_200)
    c = (d * 12000 + s) // (2 * s)       # floor(d*6000/s + 1/2)
    exact = c / 100
    if (d * 12000) % s == 0 and ((d * 12000) // s) % 2 == 1: cnt["half"] += 1
    if round(d * 60 / s, 2) != exact: cnt["py_round_mul"] += 1
    if round(d / (s / 60), 2) != exact:
        cnt["py_round_div"] += 1
        if len(ex) < 3: ex.append((d, s, exact, round(d / (s / 60), 2)))
    if round(d / s * 60, 2) != exact: cnt["py_round_dsm"] += 1
    if float(f"{d / (s / 60):.2f}") != exact: cnt["fmt_div"] += 1
print(f"  N={N}, цілі метри 50–600 км, цілі секунди 0,5–12 год:", cnt, "приклади:", ex)
# «круглі» сценарії: відстані кратні 1000 м, час кратний 30 с
cnt2 = {"half": 0, "py_round_div": 0, "py_round_mul": 0}; N2 = 0
for d in range(50_000, 600_001, 1000):
    for s in range(1800, 43_201, 30):
        N2 += 1
        c = (d * 12000 + s) // (2 * s); exact = c / 100
        if (d * 12000) % s == 0 and ((d * 12000) // s) % 2 == 1: cnt2["half"] += 1
        if round(d / (s / 60), 2) != exact: cnt2["py_round_div"] += 1
        if round(d * 60 / s, 2) != exact: cnt2["py_round_mul"] += 1
print(f"  «круглі» числа (метри кратні 1000, секунди кратні 30): N={N2}", cnt2)

print("\n=== 7. Метри як float: скільки знаків після коми дає звичайна серіалізація ===")
import math as m
def hav(lat1, lon1, lat2, lon2):
    R = 6371008.8; p1, p2 = m.radians(lat1), m.radians(lat2); dp = p2 - p1; dl = m.radians(lon2 - lon1)
    a = m.sin(dp/2)**2 + m.cos(p1)*m.cos(p2)*m.sin(dl/2)**2
    return 2 * R * m.asin(m.sqrt(a))
for v in (hav(50.45, 30.52, 49.84, 24.03), 100000 / 3, 152.3404 * 1000, 123456.789 * 1.1):
    t = json.dumps(v); print("  json.dumps ->", t, "; знаків після коми:", len(t.split(".")[1]) if "." in t else 0)
