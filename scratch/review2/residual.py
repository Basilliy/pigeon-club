import importlib, sys, time
sys.path.insert(0, "/w/new")
race_mod = importlib.import_module("pigeon.core.race"); m = importlib.import_module("pigeon.core.model")
REL = 1_780_000_000_000_000
for arrivals, power_ons in ((2000, 10000), (1000, 5000), (200, 1000)):
    r = m.Race("R", REL, tuple(m.Entry(f"r{i}", "LA") for i in range(arrivals)), {"LA": "100000"})
    ev = [m.TimerEvent("T", -(i + 1), "power_on") for i in range(power_ons)] + [m.TimerEvent("T", 0, "clock_check", REL, REL)]
    ev += [m.TimerEvent("T", i + 1, "arrival", REL + (3600 + i) * 1_000_000, None, "R", f"r{i}") for i in range(arrivals)]
    t = time.perf_counter(); o = race_mod.compute_race(r, ev, [])
    print(f"{arrivals} arrivals, {power_ons} power_on of one timer: {time.perf_counter() - t:.2f}s, finished={sum(e.status == 'finished' for e in o.entries)}")
