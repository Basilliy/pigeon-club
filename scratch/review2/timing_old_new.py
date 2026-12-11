"""The inputs of T4.22 (b), T4.23, T4.24, T13.12 on the core before the fixes (e1c4c57) and at HEAD."""
import importlib, sys, time
def load(root):
    for k in [k for k in sys.modules if k == "pigeon" or k.startswith("pigeon.")]:
        del sys.modules[k]
    sys.path.insert(0, root)
    try:
        return (importlib.import_module("pigeon.core.race"), importlib.import_module("pigeon.core.season"), importlib.import_module("pigeon.core.model"))
    finally:
        sys.path.remove(root)
REL = 1_780_000_000_000_000
def run(name, impl):
    race_mod, season, m = impl
    def timed(label, f):
        t = time.perf_counter(); r = f(); print(f"  {name} {label}: {time.perf_counter() - t:.2f}s -> {r}")
    r23 = m.Race("R", REL, tuple(m.Entry(f"r{i}", "LA") for i in range(20000)), {"LA": "100000"})
    reps = [m.RingReplacement(f"x{i}", f"y{i}") for i in range(2000)]
    timed("T4.23 (20 000 entries, 2000 replacements)", lambda: len(race_mod.compute_race(r23, [], reps).entries))
    r24 = m.Race("R", REL, tuple(m.Entry(f"r{i}", "LA") for i in range(30000)), {"LA": "100000"})
    ev = [m.TimerEvent("T", 0, "clock_check", REL, REL)] + [m.TimerEvent("T", i + 1, "arrival", REL + (3600 + i) * 1_000_000, None, "R", f"r{i}") for i in range(5000)]
    timed("T4.24 (30 000 entries, 5000 arrivals)", lambda: sum(e.status == "finished" for e in race_mod.compute_race(r24, ev, []).entries))
    races = [m.Race(f"R{n:03d}", REL, tuple(m.Entry(f"r{n}-{i}", "LA") for i in range(100)), {"LA": "100000"}) for n in range(100)]
    timed("T13.12 (100 races x 100 entries, 2000 replacements)", lambda: len(season.season_reliability(races, [], reps)))
    if name == "NEW":
        r22 = m.Race("R", REL, tuple(m.Entry(f"r{i}", "LA") for i in range(2500)), {"LA": "1." + "7" * 1_000_000})
        timed("T4.22b (2500 entries, a million digits)", lambda: {e.status for e in race_mod.compute_race(r22, [], []).entries})
run("OLD", load("/w/old")); run("NEW", load("/w/new"))
