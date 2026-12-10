"""Додаткові перевірки для docs/01-analysis.md (не код застосунку).
Запуск: python3 scratch/verify_extra.py"""
import math, sys
from fractions import Fraction
sys.path.insert(0, "scratch")
from verify_examples import compute, round2

D = "2026-06-01T"; Y = "2000-01-01T"
race = {"type": "race", "race_id": "R2", "release_at": D + "06:00:00Z",
        "entries": [{"ring": "UA-26-0020", "loft_id": "L7"}], "distances_m": {"L7": 90000}}
t7 = [
    {"type": "power_on", "timer_id": "T7", "seq": 1, "clock": Y + "00:00:00Z"},
    {"type": "arrival", "timer_id": "T7", "seq": 2, "race_id": "R2", "ring": "UA-26-0020", "clock": Y + "00:20:00Z"},
    {"type": "clock_check", "timer_id": "T7", "seq": 4, "clock": Y + "01:00:00Z", "true_time": D + "08:10:00Z"},
]
late_power_on = {"type": "power_on", "timer_id": "T7", "seq": 3, "clock": Y + "00:00:00Z"}
print("П10 до запізнілого power_on:", compute([race] + t7, "R2"))
print("П10 після запізнілого power_on (seq 3):", compute([race] + t7 + [late_power_on], "R2"))
print("П10 лише arrival (power_on і clock_check ще не дійшли):", compute([race, t7[1]], "R2"))
print("П10 arrival + power_on, без clock_check:", compute([race, t7[0], t7[1]], "R2"))
print("П10 arrival + clock_check, power_on ще не дійшов:", compute([race, t7[1], t7[2]], "R2"))

# П11: повторний захід у відкаліброваному сегменті після заходу в сегменті без clock_check
race3 = {"type": "race", "race_id": "R3", "release_at": D + "06:00:00Z",
         "entries": [{"ring": "UA-26-0030", "loft_id": "L8"}], "distances_m": {"L8": 90000}}
t8 = [
    {"type": "power_on", "timer_id": "T8", "seq": 1, "clock": Y + "00:00:00Z"},
    {"type": "arrival", "timer_id": "T8", "seq": 2, "race_id": "R3", "ring": "UA-26-0030", "clock": Y + "00:30:00Z"},
    {"type": "power_on", "timer_id": "T8", "seq": 3, "clock": Y + "00:00:00Z"},
    {"type": "clock_check", "timer_id": "T8", "seq": 4, "clock": Y + "00:10:00Z", "true_time": D + "08:00:00Z"},
    {"type": "arrival", "timer_id": "T8", "seq": 5, "race_id": "R3", "ring": "UA-26-0030", "clock": Y + "00:15:00Z"},
]
print("П11 базове правило (беремо найраніший захід з ВІДОМИМ часом):", compute([race3] + t8, "R3"))

# Пошук випадку, де «наївне» округлення float розходиться з точним half-up
def js_round(x):  # аналог Math.round(x*100)/100
    return math.floor(x * 100 + 0.5) / 100
found = []
for d in range(50000, 400000, 1):
    num = 12000 * d
    for s in (3600, 4500, 5400, 6000, 7200, 8000, 9000, 9600, 10800, 12000, 14400, 16000):
        if num % s == 0 and (num // s) % 2 == 1:
            exact = round2(Fraction(d) * 60 / s)
            naive = js_round(d * 60 / s)
            py = round(d * 60 / s, 2)
            if float(exact) != naive or float(exact) != py:
                found.append((d, s, str(exact), naive, py))
    if len(found) >= 5:
        break
print("Розбіжності точного half-up з float (d, s, exact, js-подібне, python round):")
for f in found:
    print("  ", f)
