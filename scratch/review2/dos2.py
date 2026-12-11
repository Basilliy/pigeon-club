import sys, time
sys.path.insert(0, "/tmp/review2")
from dos1 import Probe, get, post, race
with Probe() as p:
    time.sleep(0.5)
    for path in ("/races/OLD-BIG/results", "/api/v1/races/OLD-BIG", "/races/OLD-EXP/results", "/api/v1/races/OLD-EXP", "/api/v1/races", "/api/v1/birds"):
        g = get(path)
        print(f"GET {path} -> {g[0]} len={g[1]} {g[2][:50]} in {g[3]:.3f}s")
    # a repeat of the stored race: the duplicate check reads the stored million-digit text
    for name, token in (("OLD-BIG", "1.7"), ("OLD-EXP", "5")):
        s = post(race(name, 3, token))
        print(f"POST race {name} again with other content -> {s[0]} {s[1]} in {s[2]:.3f}s")
    time.sleep(0.5)
print(p.text())
