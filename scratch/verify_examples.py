"""Перевірка числових прикладів для docs/01-analysis.md.
Це НЕ код застосунку: мінімальна еталонна модель правил із розділу 4,
потрібна лише щоб порахувати приклади виконанням, а не в голові.
Запуск: python3 scratch/verify_examples.py
"""
import itertools, json, random
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
from fractions import Fraction


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def round2(fr, mode=ROUND_HALF_UP):
    # точне округлення раціонального числа до 2 знаків
    scaled = Fraction(fr) * 100
    q, r = divmod(scaled.numerator, scaled.denominator)
    twice = 2 * r
    if twice > scaled.denominator or (twice == scaled.denominator and (mode == ROUND_HALF_UP or q % 2 == 1)):
        q += 1
    return (Decimal(q) / Decimal(100)).quantize(Decimal("0.01"))


def compute(events, race_id, post_check_reading="A"):
    """post_check_reading: 'A' — clock_check не змінює годинник (зсув діє на весь сегмент);
    'B' — після clock_check годинник показує правильний час."""
    # 1. дедуплікація
    race = None
    timer = {}      # (timer_id, seq) -> event, перший виграє
    links = set()
    for e in events:
        t = e["type"]
        if t == "race":
            if e["race_id"] == race_id and race is None:
                race = e
        elif t in ("arrival", "power_on", "clock_check"):
            timer.setdefault((e["timer_id"], e["seq"]), e)
        elif t == "ring_replaced":
            links.add((e["old_ring"], e["new_ring"]))
    if race is None:
        return None
    # 2. тотожність птаха: класи еквівалентності кілець
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in links:
        parent[find(a)] = find(b)
    # 3. поправка годинника
    by_timer = {}
    for (tid, seq), e in timer.items():
        by_timer.setdefault(tid, []).append(e)
    for tid in by_timer:
        by_timer[tid].sort(key=lambda e: e["seq"])

    def true_time(e):
        evs = by_timer[e["timer_id"]]
        s = e["seq"]
        start = max([x["seq"] for x in evs if x["type"] == "power_on" and x["seq"] <= s], default=None)
        end = min([x["seq"] for x in evs if x["type"] == "power_on" and x["seq"] > s], default=None)
        checks = [x for x in evs if x["type"] == "clock_check"
                  and (start is None or x["seq"] > start) and (end is None or x["seq"] < end)]
        after = [c for c in checks if c["seq"] > s]
        before = [c for c in checks if c["seq"] < s]
        if after:
            c = min(after, key=lambda c: c["seq"])
            return ts(e["clock"]) + (ts(c["true_time"]) - ts(c["clock"]))
        if before:
            c = max(before, key=lambda c: c["seq"])
            if post_check_reading == "B":
                return ts(e["clock"])
            return ts(e["clock"]) + (ts(c["true_time"]) - ts(c["clock"]))
        if start is None:
            return ts(e["clock"])       # до першого вимкнення світла годинник правильний
        return None                      # сегмент без clock_check: час невідомий

    release = ts(race["release_at"])
    entry_rings = [en["ring"] for en in race["entries"]]
    out = []
    for en in race["entries"]:
        dist = race["distances_m"].get(en["loft_id"])
        if dist is None or dist <= 0:
            continue
        best = None
        for e in timer.values():
            if e["type"] != "arrival" or e.get("race_id") != race_id:
                continue
            r = e["ring"]
            if r != en["ring"]:
                if r in entry_rings:          # точний збіг з іншим записом має пріоритет
                    continue
                if find(r) != find(en["ring"]):
                    continue
            tt = true_time(e)
            if tt is None or tt <= release:
                continue
            if best is None or tt < best:
                best = tt
        if best is None:
            continue
        secs = Fraction((best - release).total_seconds()).limit_denominator(10**6)
        speed = Fraction(dist) * 60 / secs
        out.append((speed, en["ring"]))
    out.sort(key=lambda x: (-x[0], x[1]))
    return [{"ring": r, "speed_m_per_min": str(round2(s))} for s, r in out]


R = "R1"
D = "2026-06-01T"
Y = "2000-01-01T"
events = [
    {"type": "race", "race_id": R, "release_at": D + "06:00:00Z",
     "entries": [
         {"ring": "UA-26-0001", "loft_id": "L1"}, {"ring": "UA-26-0002", "loft_id": "L1"},
         {"ring": "UA-26-0003", "loft_id": "L2"}, {"ring": "UA-26-0004", "loft_id": "L2"},
         {"ring": "UA-26-0005", "loft_id": "L3"}, {"ring": "UA-26-0006", "loft_id": "L3"},
         {"ring": "UA-26-0007", "loft_id": "L4"}, {"ring": "UA-26-0008", "loft_id": "L1"},
         {"ring": "UA-26-0009", "loft_id": "L1"}, {"ring": "UA-26-0010", "loft_id": "L6"},
         {"ring": "UA-26-0011", "loft_id": "L1"}, {"ring": "UA-26-0012", "loft_id": "L1"},
     ],
     "distances_m": {"L1": 100000, "L2": 120000, "L3": 90000, "L4": 150000, "L6": 246913}},
    # П1 базовий
    {"type": "arrival", "timer_id": "T1", "seq": 1, "race_id": R, "ring": "UA-26-0001", "clock": D + "07:12:30Z"},
    # П2 фільтри
    {"type": "arrival", "timer_id": "T1", "seq": 2, "race_id": R, "ring": "UA-26-0002", "clock": D + "05:50:00Z"},
    {"type": "arrival", "timer_id": "T1", "seq": 3, "race_id": R, "ring": "UA-26-0002", "clock": D + "06:00:00Z"},
    {"type": "arrival", "timer_id": "T1", "seq": 4, "race_id": R, "ring": "UA-26-0002", "clock": D + "07:20:00Z"},
    {"type": "arrival", "timer_id": "T1", "seq": 5, "race_id": R, "ring": "UA-26-0002", "clock": D + "07:25:00Z"},
    {"type": "arrival", "timer_id": "T1", "seq": 6, "race_id": R, "ring": "UA-26-0999", "clock": D + "06:30:00Z"},
    # П3 і П4: вимкнення світла на T2
    {"type": "power_on", "timer_id": "T2", "seq": 10, "clock": Y + "00:00:00Z"},
    {"type": "arrival", "timer_id": "T2", "seq": 11, "race_id": R, "ring": "UA-26-0003", "clock": Y + "00:40:00Z"},
    {"type": "clock_check", "timer_id": "T2", "seq": 12, "clock": Y + "01:00:00Z", "true_time": D + "07:50:00Z"},
    {"type": "arrival", "timer_id": "T2", "seq": 13, "race_id": R, "ring": "UA-26-0004", "clock": Y + "01:10:00Z"},
    # П5: два вимкнення, між ними немає clock_check
    {"type": "power_on", "timer_id": "T3", "seq": 1, "clock": Y + "00:00:00Z"},
    {"type": "arrival", "timer_id": "T3", "seq": 2, "race_id": R, "ring": "UA-26-0005", "clock": Y + "00:30:00Z"},
    {"type": "power_on", "timer_id": "T3", "seq": 3, "clock": Y + "00:00:00Z"},
    {"type": "clock_check", "timer_id": "T3", "seq": 4, "clock": Y + "00:10:00Z", "true_time": D + "08:00:00Z"},
    {"type": "arrival", "timer_id": "T3", "seq": 5, "race_id": R, "ring": "UA-26-0006", "clock": Y + "00:15:00Z"},
    # П6: годинник поспішає, звірка до заходу
    {"type": "power_on", "timer_id": "T4", "seq": 1, "clock": "2030-01-01T00:00:00Z"},
    {"type": "clock_check", "timer_id": "T4", "seq": 2, "clock": "2030-01-01T00:05:00Z", "true_time": D + "05:00:00Z"},
    {"type": "arrival", "timer_id": "T4", "seq": 3, "race_id": R, "ring": "UA-26-0007", "clock": "2030-01-01T03:05:00Z"},
    # П7: ланцюжок кілець
    {"type": "ring_replaced", "old_ring": "UA-26-0008", "new_ring": "UA-26-0108"},
    {"type": "ring_replaced", "old_ring": "UA-26-0108", "new_ring": "UA-26-0208"},
    {"type": "arrival", "timer_id": "T1", "seq": 20, "race_id": R, "ring": "UA-26-0208", "clock": D + "07:40:00Z"},
    # П8: округлення
    {"type": "arrival", "timer_id": "T1", "seq": 21, "race_id": R, "ring": "UA-26-0009", "clock": D + "06:51:12Z"},
    {"type": "arrival", "timer_id": "T6", "seq": 1, "race_id": R, "ring": "UA-26-0010", "clock": D + "09:20:00Z"},
    # П9: чужий race_id і забута заміна кільця
    {"type": "arrival", "timer_id": "T1", "seq": 22, "race_id": "R0", "ring": "UA-26-0011", "clock": D + "07:00:00Z"},
    {"type": "arrival", "timer_id": "T1", "seq": 23, "race_id": R, "ring": "UA-26-0112", "clock": D + "07:05:00Z"},
]

def main():
    base = compute(events, R)
    print("== Читання A (обране) ==")
    for row in base:
        print(row)

    print("\n== Читання B (після clock_check годинник правильний) ==")
    for row in compute(events, R, "B"):
        print(row)

    print("\n== П7 без ring_replaced / лише з першою ланкою ==")
    no_links = [e for e in events if e["type"] != "ring_replaced"]
    print("без подій:", any(r["ring"] == "UA-26-0008" for r in compute(no_links, R)))
    one_link = [e for e in events if not (e["type"] == "ring_replaced" and e["old_ring"] == "UA-26-0108")]
    print("лише перша ланка:", any(r["ring"] == "UA-26-0008" for r in compute(one_link, R)))

    print("\n== Незалежність від порядку та повторів (500 перестановок) ==")
    rnd = random.Random(42)
    ok = True
    for _ in range(500):
        ev = events + [rnd.choice(events) for _ in range(rnd.randint(0, 15))]
        rnd.shuffle(ev)
        if compute(ev, R) != base:
            ok = False
            break
    print("усі перестановки дають той самий результат:", ok)

    print("\n== Окремі розрахунки ==")
    def show(name, dist, secs):
        sp = Fraction(dist) * 60 / secs
        print(f"{name}: {dist} м / {secs} с = {secs/60} хв -> точно {float(sp)!r} ({sp}); "
              f"half-up {round2(sp)}; half-even {round2(sp, ROUND_HALF_EVEN)}; "
              f"python round(float) {round(dist*60/secs, 2)!r}; python format {dist*60/secs:.2f}; "
              f"python round(dist/(secs/60)) {round(dist/(secs/60), 2)!r}")
    show("П1", 100000, 4350)
    show("П2", 100000, 4800)
    show("П3", 120000, 5400)
    show("П4", 120000, 7200)
    show("П5", 90000, 7500)
    show("П6", 150000, 7200)
    show("П7", 100000, 6000)
    show("П8а", 100000, 3072)
    show("П8б", 246913, 12000)

    print("\n== Зсуви годинника ==")
    for name, c, t in [("T2", Y + "01:00:00Z", D + "07:50:00Z"), ("T3", Y + "00:10:00Z", D + "08:00:00Z"),
                       ("T4", "2030-01-01T00:05:00Z", D + "05:00:00Z")]:
        off = ts(t) - ts(c)
        print(name, "offset секунд:", int(off.total_seconds()))
    for name, c, cc, t in [("UA-26-0003", Y + "00:40:00Z", Y + "01:00:00Z", D + "07:50:00Z"),
                           ("UA-26-0004", Y + "01:10:00Z", Y + "01:00:00Z", D + "07:50:00Z"),
                           ("UA-26-0006", Y + "00:15:00Z", Y + "00:10:00Z", D + "08:00:00Z"),
                           ("UA-26-0007", "2030-01-01T03:05:00Z", "2030-01-01T00:05:00Z", D + "05:00:00Z")]:
        print(name, "справжній час:", (ts(c) + (ts(t) - ts(cc))).strftime("%Y-%m-%dT%H:%M:%SZ"))


if __name__ == "__main__":
    main()
