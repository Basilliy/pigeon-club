import json
from fractions import Fraction
from decimal import Decimal
from ref import *
fx = json.load(open('/tmp/critic/fixtures.json'))
D = "2026-06-01T"; Y = "2000-01-01T"
ok = True
def chk(name, got, want):
    global ok
    good = got == want; ok &= good
    print(("OK  " if good else "FAIL"), name, "" if good else f"\n   got  {got}\n   want {want}")
def t(s):  # запис плану: без дати = 2026-06-01; "2000:" = 2000-01-01
    if s.startswith("2000:"): return Y + s[5:].strip() + "Z"
    if "T" in s: return s
    return D + s + "Z"
P = lambda seq: {"type": "power_on", "seq": seq}
C = lambda seq, c, tt: {"type": "clock_check", "seq": seq, "clock": t(c), "true_time": t(tt)}
def tt(evs, seq, clock):
    r = true_time(evs, seq, us(t(clock)))
    return (r[0], fmt(r[1]), r[2], r[3]) if r[0] == "known" else r
chk("Т2.1", tt([], 1, "07:12:30"), ("known", D+"07:12:30Z", "first_segment", None))
e23 = [P(10), C(12, "2000:01:00:00", "07:50:00")]
chk("Т2.2", tt(e23, 11, "2000:00:40:00"), ("known", D+"07:30:00Z", "check_after", 12))
chk("Т2.2 зсув", (us(t("07:50:00")) - us(t("2000:01:00:00"))) // 10**6, 833611800)
chk("Т2.3", tt(e23, 13, "2000:01:10:00"), ("known", D+"08:00:00Z", "check_before", 12))
e4 = [P(1), C(2, "2030-01-01T00:05:00Z", "05:00:00")]
chk("Т2.4", tt(e4, 3, "2030-01-01T03:05:00Z")[:2] + ((us(t("05:00:00")) - us("2030-01-01T00:05:00Z")) // 10**6,), ("known", D+"08:00:00Z", -113166300))
e5 = [P(1), P(3), C(4, "2000:00:10:00", "08:00:00")]
chk("Т2.5", tt(e5, 2, "2000:00:30:00"), ("unknown", "no_check_in_segment"))
chk("Т2.6", tt(e5, 5, "2000:00:15:00")[:2], ("known", D+"08:05:00Z"))
chk("Т2.7", tt([], 2, "2000:00:20:00"), ("known", Y+"00:20:00Z", "first_segment", None))
chk("Т2.8", tt([P(1)], 2, "2000:00:20:00"), ("unknown", "no_check_in_segment"))
c4 = C(4, "2000:01:00:00", "08:10:00")
chk("Т2.9", tt([c4], 2, "2000:00:20:00"), ("known", D+"07:30:00Z", "check_after", 4))
chk("Т2.10", tt([P(1), c4], 2, "2000:00:20:00")[:2], ("known", D+"07:30:00Z"))
chk("Т2.11", tt([P(1), P(3), c4], 2, "2000:00:20:00"), ("unknown", "no_check_in_segment"))
e12 = [P(1), C(3, "2000:00:10:00", "07:00:00"), C(6, "2000:00:40:00", "07:30:10")]
chk("Т2.12", tt(e12, 2, "2000:00:05:00"), ("known", D+"06:55:00Z", "check_after", 3))
chk("Т2.13", tt(e12, 4, "2000:00:20:00"), ("known", D+"07:10:10Z", "check_after", 6))
chk("Т2.14", tt(e12, 7, "2000:00:50:00"), ("known", D+"07:40:10Z", "check_before", 6))
chk("Т2.12 зсуви", [(us(c["true_time"]) - us(c["clock"])) // 10**6 for c in e12[1:]], [833611800, 833611810])
chk("Т2.15", tt([P(1), C(2, "2000:00:10:00", "07:00:00"), P(3)], 4, "2000:00:05:00"), ("unknown", "no_check_in_segment"))
chk("Т2.16", tt([P(1), C(3, "1970-01-01T01:00:00Z", "07:50:00")], 2, "1970-01-01T00:40:00Z")[:2], ("known", D+"07:30:00Z"))
chk("Т2.17", tt([P(1), C(3, "2000-01-01T00:00:00Z", "2026-06-01T00:00:00Z")], 2, "9999-12-31T00:00:00Z"), ("unknown", "time_out_of_range"))
chk("Р-3 межі", (us("0001-01-01T00:00:00Z"), us("9999-12-31T23:59:59.999999Z")), (-62135596800000000, 253402300799999999))
# Т6.3
for s, w in [("2026-06-01T10:12:30+03:00", 1780297950000000), ("2026-06-01T07:12:30", 1780297950000000), ("2026-06-01T07:12:30.5Z", 1780297950500000),
             ("2026-06-01T07:12:30.123456789Z", 1780297950123456), ("1969-12-31T23:59:59Z", -1000000), ("2000-02-29T12:00:00Z", 951825600000000)]:
    chk("Т6.3 " + s, us(s), w)

def race(rid, entries, dist, rel="06:00:00"):
    return {"type": "race", "race_id": rid, "release_at": t(rel), "entries": [{"ring": r, "loft_id": l} for r, l in entries], "distances_m": dist}
def A(timer, seq, ring, clock, rid="Q"):
    e = {"type": "arrival", "timer_id": timer, "seq": seq, "clock": t(clock)}
    if rid is not None: e["race_id"] = rid
    if ring is not None: e["ring"] = ring
    return e
def PO(timer, seq): return {"type": "power_on", "timer_id": timer, "seq": seq}
def CC(timer, seq, c, tt_): return {"type": "clock_check", "timer_id": timer, "seq": seq, "clock": t(c), "true_time": t(tt_)}
def run(r, evs, repl=()):
    out, an = compute_race(r, evs, set(repl))
    return {o["ring"]: o for o in out}, an
# Т4.2 на Ф-А
races, timer, repl = split(fx["fa"])
out, an = compute_race(races["R1"], timer, repl)
want = {"UA-26-0001": ("finished", "T1", 1, "07:12:30", 4350, Fraction(40000, 29)), "UA-26-0002": ("finished", "T1", 4, "07:20:00", 4800, Fraction(1250)),
        "UA-26-0003": ("finished", "T2", 11, "07:30:00", 5400, Fraction(4000, 3)), "UA-26-0004": ("finished", "T2", 13, "08:00:00", 7200, Fraction(1000)),
        "UA-26-0005": ("clock_unknown",), "UA-26-0006": ("finished", "T3", 5, "08:05:00", 7500, Fraction(720)),
        "UA-26-0007": ("finished", "T4", 3, "08:00:00", 7200, Fraction(1250)), "UA-26-0008": ("finished", "T1", 20, "07:40:00", 6000, Fraction(1000)),
        "UA-26-0009": ("finished", "T1", 21, "06:51:12", 3072, Fraction(15625, 8)), "UA-26-0010": ("finished", "T6", 1, "09:20:00", 12000, Fraction(246913, 200)),
        "UA-26-0011": ("no_arrival",), "UA-26-0012": ("no_arrival",)}
got = {o["ring"]: ((o["status"], o["timer_id"], o["seq"], fmt(o["arrived_at"])[11:19], o["flight_us"] // 10**6, o["speed"]) if o["status"] == "finished" else (o["status"],)) for o in out}
chk("Т4.2", got, want); chk("Т4.2 без doubtful і аномалій", (any(o.get("doubtful") for o in out), an), (False, []))
chk("Т4.2 кільце заходу 0008", [o["arrival_ring"] for o in out if o["ring"] == "UA-26-0008"], ["UA-26-0208"])
LA = {"LA": 100000}
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("TA", 1, "X-1", "05:50:00"), A("TA", 2, "X-1", "06:00:00")]); chk("Т4.4", o["X-1"]["status"], "only_before_release")
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("TA", 1, "X-1", "06:00:01")]); chk("Т4.5", (o["X-1"]["status"], o["X-1"]["speed"], token(o["X-1"]["speed"])), ("finished", Fraction(6000000), "6000000.00"))
o, _ = run(race("Q", [("X-1", "L9"), ("X-2", "L0"), ("X-3", "LN"), ("X-4", "LA")], {"L0": 0, "LN": -5, "LA": 100000}), [A("TA", i, f"X-{i}", "07:20:00") for i in (1, 2, 3, 4)])
chk("Т4.6", [o[f"X-{i}"]["status"] for i in (1, 2, 3, 4)] + [o["X-4"]["speed"]], ["no_distance"] * 3 + ["finished", Fraction(1250)])
o, an = run(race("Q", [("X-1", "LA"), ("X-1", "LB")], {"LA": 100000, "LB": 200000}), [A("TA", 1, "X-1", "07:20:00")]); chk("Т4.7", (len(o), o["X-1"]["speed"], an), (1, Fraction(1250), [("duplicate_entry_ring", "X-1")]))
o, _ = run(race("Q", [("X-1", "LA"), ("X-2", "LA")], LA), [A("TA", 1, "X-2", "07:20:00")], [("X-1", "X-2")]); chk("Т4.8", (o["X-2"]["status"], o["X-2"]["speed"], o["X-1"]["status"]), ("finished", Fraction(1250), "no_arrival"))
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("TA", 1, "X-2", "07:20:00")], [("X-1", "X-2")]); chk("Т4.9", (o["X-1"]["status"], o["X-1"]["speed"], o["X-1"]["arrival_ring"]), ("finished", Fraction(1250), "X-2"))
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("TA", 5, "X-1", "07:30:00"), A("TB", 9, "X-1", "07:20:00")]); chk("Т4.10", (o["X-1"]["timer_id"], o["X-1"]["seq"], o["X-1"]["speed"]), ("TB", 9, Fraction(1250)))
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("TA", 1, "X-1", "2026-06-01T07:12:30.500Z")]); chk("Т4.11", (o["X-1"]["flight_us"], o["X-1"]["speed"]), (4350500000, Fraction(12000000, 8701)))
o, _ = run(race("Q", [("X-1", "LA")], {"LA": "100000.5"}), [A("TA", 1, "X-1", "07:20:00")]); chk("Т4.12", o["X-1"]["speed"], Fraction(200001, 160))
races, timer, repl = split(fx["fa"]); o3, _ = compute_race(races["R3"], timer, repl)
chk("Т4.13", (o3[0]["status"], fmt(o3[0]["arrived_at"]), o3[0]["speed"], o3[0]["doubtful"]), ("finished", D+"08:05:00Z", Fraction(720), True))
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("T9", 1, "X-1", "07:20:00"), PO("T9", 2), A("T9", 3, "X-1", "2000:00:30:00")]); chk("Т4.14", (o["X-1"]["speed"], o["X-1"]["doubtful"]), (Fraction(1250), False))
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("T9", 1, "X-1", "07:20:00"), PO("TZ", 1), A("TZ", 2, "X-1", "2000:00:30:00")]); chk("Т4.15", (o["X-1"]["speed"], o["X-1"]["doubtful"]), (Fraction(1250), True))
o, _ = run(race("Q", [("X-1", "LA")], LA), [A("TA", 1, "X-1", "07:20:00", rid=None), A("TA", 2, "X-1", "07:20:00", rid="OTHER"), A("TA", 3, None, "07:20:00")]); chk("Т4.16", o["X-1"]["status"], "no_arrival")
r2 = races["R2"]; t7 = {e["seq"]: e for e in timer if e["timer_id"] == "T7"}; late = fx["late"]
states = [[t7[2]], [t7[1], t7[2]], [t7[2], t7[4]], [t7[1], t7[2], t7[4]], [t7[1], t7[2], t7[4], late]]
chk("Т4.17", [compute_race(r2, s, set())[0][0]["status"] for s in states], ["only_before_release", "clock_unknown", "finished", "finished", "clock_unknown"])
ev18 = [PO("TX", 1), CC("TX", 3, "2000:00:10:00", "07:00:00"), CC("TX", 6, "2000:00:40:00", "07:30:10"), A("TX", 4, "X-1", "2000:00:20:00")]
o, an = run(race("Q", [("X-1", "LA")], LA), ev18); chk("Т4.18", (o["X-1"]["status"], fmt(o["X-1"]["arrived_at"]), an), ("finished", D+"07:10:10Z", [("inconsistent_clock_checks", "TX", 1)]))
# Т5.2
for m, s, w in [(100000, 3072, "1953.13"), (246913, 12000, "1234.57"), (50001, 12000, "250.01"), (50004, 9600, "312.53"), (50002, 8000, "375.02")]:
    chk(f"Т5.2 {m}/{s}", token(Fraction(m) * 60 / s), w)
o, _ = run(race("Q", [("B-2", "LA"), ("A-1", "LA")], LA), [A("TA", 1, "B-2", "07:20:00"), A("TA", 2, "A-1", "07:20:00")])
chk("Т5.3", to_protocol(list(o.values())), [{"ring": "A-1", "speed_m_per_min": "1250.00"}, {"ring": "B-2", "speed_m_per_min": "1250.00"}])
o, _ = run(race("Q", [("A-1", "LA"), ("B-2", "LB")], {"LA": 1000001, "LB": 1000004}), [A("TA", 1, "A-1", "22:40:00"), A("TA", 2, "B-2", "22:40:00")])
chk("Т5.4", (to_protocol(list(o.values())), o["A-1"]["speed"], o["B-2"]["speed"]), ([{"ring": "B-2", "speed_m_per_min": "1000.00"}, {"ring": "A-1", "speed_m_per_min": "1000.00"}], Fraction(1000001, 1000), Fraction(1000004, 1000)))
# Т8.7, Т8.10, Т10
chk("Т8.7 друга діяла б", token(Fraction(100000) * 60 / 1800), "3333.33")
evs = [r2, t7[2], t7[4], PO("T99", 1), {"type": "arrival", "timer_id": "T7", "seq": 9, "race_id": "R1", "ring": "UA-26-0020", "clock": "2000-01-01T00:25:00Z"}]
chk("Т8.10", results(evs, "R2"), [{"ring": "UA-26-0020", "speed_m_per_min": "1000.00"}])
chk("Т6.1 clock", us("2026-06-01T07:12:30Z"), 1780297950000000)
print("\nALL OK" if ok else "\nSOME FAILED")
