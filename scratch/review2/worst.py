"""The largest single events that fit into 1 MiB, through the whole stack (database included)."""
import sys, time
sys.path.insert(0, "/tmp/review2")
from dos1 import Probe, get, post
M = 1_048_576
def build(name, entries, distances):
    return ('{"type":"race","race_id":"%s","release_at":"2026-09-01T06:00:00Z","entries":[%s],"distances_m":{%s}}' % (name, entries, distances)).encode()
hundred = "1." + "7" * 98
cases = {
  "W-DIST": build("W-DIST", "", ",".join('"%d":1' % i for i in range(100000, 195000))),
  "W-100": build("W-100", ",".join('{"ring":"w%d","loft_id":"L"}' % i for i in range(31500)), '"L":' + hundred),
  "W-9500": build("W-9500", ",".join('{"ring":"v%d","loft_id":"%d"}' % (i, i) for i in range(7000)), ",".join('"%d":%s' % (i, hundred[:-len(str(i))] + str(i)) for i in range(7000))),
}
for name, body in cases.items():
    assert len(body) <= M, (name, len(body))
    with Probe() as p:
        time.sleep(0.3)
        s = post(body); d = post(body); c = post(body.replace(b"06:00:00Z", b"06:00:01Z"))
        g = get(f"/races/{name}/results"); det = get(f"/api/v1/races/{name}")
        time.sleep(0.3)
    print(f"{name}: body={len(body)} POST {s[0]} {s[1][:22]} {s[2]:.2f}s | repeat {d[1][:22]} {d[2]:.2f}s | other content {c[1][:22]} {c[2]:.2f}s | results {g[0]} len={g[1]} {g[3]:.2f}s | detail {det[0]} len={det[1]} {det[3]:.2f}s | {p.text()}")
# arrivals for every entry of W-100 would need 32 000 requests; instead read the season pages now
with Probe() as p:
    for path in ("/api/v1/races", "/api/v1/birds", "/api/v1/conflicts"):
        g = get(path, timeout=300); print(f"GET {path} -> {g[0]} len={g[1]} in {g[3]:.2f}s")
print(p.text())
