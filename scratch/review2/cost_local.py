import sys, time
sys.path.insert(0, "/home/claude/pigeon-club")
from pigeon.core.model import Race, Entry, RingReplacement, TimerEvent
from pigeon.core.race import compute_race
for n_rep in (1_000, 10_000, 100_000):
    reps = [RingReplacement(f"o{i}", f"n{i}") for i in range(n_rep)]
    race = Race("R", 0, tuple(Entry(f"b{i}", "L") for i in range(100)), {"L": "100000"})
    ev = [TimerEvent("T", i, "arrival", clock=10**9 + i, race_id="R", ring=f"b{i}") for i in range(100)]
    t = time.perf_counter(); compute_race(race, ev, reps); print(f"entries=100 replacements={n_rep}: compute_race {time.perf_counter()-t:.2f}s", flush=True)
for n in (1000, 4000):
    race = Race("R", 0, tuple(Entry(f"b{i}", "L") for i in range(n)), {"L": "100000"})
    ev = [TimerEvent("T", i, "arrival", clock=10**9 + i, race_id="R", ring=f"b{i}") for i in range(n)]
    t = time.perf_counter(); compute_race(race, ev, []); print(f"entries={n} arrivals={n} replacements=0: compute_race {time.perf_counter()-t:.2f}s", flush=True)
