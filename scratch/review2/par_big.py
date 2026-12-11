import sys, threading, time
sys.path.insert(0, "/tmp/review2")
from dos1 import Probe, get, post
def body(k):
    return ('{"type":"race","race_id":"PB-%d","release_at":"2026-09-01T06:00:00Z","entries":[%s],"distances_m":{%s}}' % (
        k, ",".join('{"ring":%d,"loft_id":1}' % i for i in range(100000, 118000)), ",".join('"%d":1' % i for i in range(100000, 145000)))).encode()
bodies = [body(k) for k in range(16)]
print("body bytes:", len(bodies[0]))
res = []
def one(b):
    res.append(post(b, timeout=120))
with Probe() as p:
    time.sleep(0.3)
    ths = [threading.Thread(target=one, args=(b,)) for b in bodies]
    t = time.time(); [x.start() for x in ths]; [x.join() for x in ths]; took = time.time() - t
    time.sleep(0.5)
codes = {}
for r in res: codes[(r[0], r[1][:24])] = codes.get((r[0], r[1][:24]), 0) + 1
print("16 parallel large races:", codes, f"in {took:.1f}s; slowest POST {max(r[2] for r in res):.1f}s;", p.text())
# every 2xx must be stored whole, every non-2xx must have stored nothing
for k in range(16):
    g = get(f"/api/v1/races/PB-{k}")
    print(k, res and g[0], g[1], end="; ")
print()
