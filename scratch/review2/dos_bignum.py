"""One POST with a JSON body under 1 MB, then one GET. Measures how long the whole app stops answering."""
import json, sys, threading, time, urllib.request, urllib.error
BASE = "http://localhost:18082"
race_id, n_entries, n_digits = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
entries = ",".join('{"ring":"%s-B%d","loft_id":"L"}' % (race_id, i) for i in range(n_entries))
body = ('{"type":"race","race_id":"%s","release_at":"2026-09-01T06:00:00Z","entries":[%s],"distances_m":{"L":1.%s}}'
        % (race_id, entries, "7" * n_digits)).encode()
print(f"body size: {len(body)} bytes ({len(body)/2**20:.2f} MiB), entries={n_entries}, digits after the point={n_digits}")
t = time.time()
req = urllib.request.Request(BASE + "/events", data=body, method="POST")
with urllib.request.urlopen(req, timeout=60) as r:
    print(f"POST /events -> {r.status} {r.read().decode()} in {time.time()-t:.2f}s")

stop = False
probe = []  # (t since start, latency or None, what)
def prober():
    while not stop:
        t0 = time.time()
        try:
            with urllib.request.urlopen(BASE + "/healthz", timeout=3) as r:
                r.read(); probe.append((t0 - start, time.time() - t0, "healthz ok"))
        except Exception as e:
            probe.append((t0 - start, None, f"healthz {type(e).__name__}"))
        time.sleep(max(0, 1 - (time.time() - t0)))
start = time.time()
th = threading.Thread(target=prober); th.start()
time.sleep(3)  # three quiet probes first
t = time.time()
try:
    with urllib.request.urlopen(f"{BASE}/races/{race_id}/results", timeout=3600) as r:
        print(f"GET /races/{race_id}/results -> {r.status} {r.read().decode()[:60]} in {time.time()-t:.1f}s")
except Exception as e:
    print(f"GET results -> {type(e).__name__} {e} after {time.time()-t:.1f}s")
time.sleep(3)
stop = True; th.join()
fails = [p for p in probe if p[1] is None]
oks = [p for p in probe if p[1] is not None]
print(f"/healthz probes (timeout 3 s, one per second): total={len(probe)} ok={len(oks)} failed={len(fails)}; slowest ok={max(p[1] for p in oks):.2f}s")
if fails:
    print(f"first failure at +{fails[0][0]:.0f}s, last failure at +{fails[-1][0]:.0f}s ({fails[0][2]})")
