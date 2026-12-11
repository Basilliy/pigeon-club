import json, math, sys, urllib.request
from fractions import Fraction
sys.path.insert(0, "/tmp/review2")
from dos1 import post
BASE = "http://localhost:18082"
tokens = {  # token -> exact metres, written by hand
  "0." + "0" * 90 + "1e+00092": Fraction(10),
  "1" + "0" * 29: Fraction(10**29),
  "9" * 30: Fraction(10**30 - 1),
  "100000." + "0" * 93: Fraction(100000),
  "1E5": Fraction(100000),
  "1e-30": Fraction(1, 10**30),
  "123456789012345678901234567890e-25": Fraction(123456789012345678901234567890, 10**25),
  "0.5": Fraction(1, 2),
  "60000.3": Fraction(600003, 10),
  "0." + "0" * 29 + "1": Fraction(1, 10**30),
  "1." + "0" * 97 + "1": 1 + Fraction(1, 10**98),
}
assert all(len(t) <= 100 for t in tokens)
entries = ",".join('{"ring":"SP-%d","loft_id":"SP-L%d"}' % (i, i) for i in range(len(tokens)))
dist = ",".join('"SP-L%d":%s' % (i, t) for i, t in enumerate(tokens))
print(post(('{"type":"race","race_id":"SP","release_at":"2026-06-01T06:00:00Z","entries":[%s],"distances_m":{%s}}' % (entries, dist)).encode())[:2])
for i in range(len(tokens)):
    post(json.dumps({"type": "arrival", "timer_id": "SP-T", "seq": i, "race_id": "SP", "ring": f"SP-{i}", "clock": "2026-06-01T07:00:00.25Z"}).encode())
flight = 3600_250_000
exp = []
for i, (t, m) in enumerate(tokens.items()):
    s = m * 60_000_000 / flight
    h = math.floor(s * 100 + Fraction(1, 2))
    exp.append((s, f"SP-{i}", f"{h // 100}.{h % 100:02d}"))
exp.sort(key=lambda x: (-x[0], x[1]))
expected = [(r, v) for _, r, v in exp]
got = [(x["ring"], x["speed_m_per_min"]) for x in json.loads(urllib.request.urlopen(BASE + "/races/SP/results").read().decode(), parse_float=str, parse_int=str)]
print("equal:", got == expected); 
for e, g in zip(expected, got): print("  ", e, g if g != e else "")
