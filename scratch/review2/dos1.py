"""Attempt 2: the events of blocking defect 1 against the fixed app. No pigeon import."""
import sys, threading, time, urllib.request, urllib.error
BASE = "http://localhost:18082"

def post(body, timeout=120):
    t = time.time()
    req = urllib.request.Request(BASE + "/events", data=body, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode()[:120], time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:120], time.time() - t

def get(path, timeout=120):
    t = time.time()
    try:
        with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
            b = r.read().decode()
            return r.status, len(b), b[:80], time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, 0, e.read().decode()[:80], time.time() - t
    except Exception as e:
        return type(e).__name__, 0, str(e)[:80], time.time() - t

class Probe:
    def __enter__(self):
        self.stop = False; self.lat = []; self.fail = 0
        self.th = threading.Thread(target=self.run); self.th.start(); return self
    def run(self):
        while not self.stop:
            t0 = time.time()
            try:
                with urllib.request.urlopen(BASE + "/healthz", timeout=3) as r:
                    r.read(); self.lat.append(time.time() - t0)
            except Exception:
                self.fail += 1
            time.sleep(0.05)
    def __exit__(self, *a):
        self.stop = True; self.th.join()
    def text(self):
        return f"healthz probes ok={len(self.lat)} failed={self.fail} slowest={max(self.lat, default=0):.3f}s"

def race(race_id, n_entries, meters, loft="L"):
    entries = ",".join('{"ring":"%s-B%d","loft_id":"%s"}' % (race_id, i, loft) for i in range(n_entries))
    return ('{"type":"race","race_id":"%s","release_at":"2026-09-01T06:00:00Z","entries":[%s],"distances_m":{"%s":%s}}'
            % (race_id, entries, loft, meters)).encode()

if __name__ == "__main__":
    for name, n, digits in (("D2-A", 2, 990000), ("D2-B", 12, 990000), ("D2-C", 2500, 900000)):
        body = race(name, n, "1." + "7" * digits)
        with Probe() as p:
            time.sleep(0.5)
            s = post(body)
            g = get(f"/races/{name}/results")
            l = get("/api/v1/races"); b = get("/api/v1/birds")
            time.sleep(0.5)
        print(f"{name}: entries={n} body={len(body)} bytes  POST -> {s[0]} {s[1]} in {s[2]:.3f}s; GET results -> {g[0]} {g[2]} in {g[3]:.3f}s; /api/v1/races {l[0]} {l[3]:.3f}s; /api/v1/birds {b[0]} {b[3]:.3f}s; {p.text()}")
    # the boundary: 100 characters are accepted, 101 are refused
    for name, token in (("D2-100", "1." + "7" * 98), ("D2-101", "1." + "7" * 99), ("D2-E100", "0." + "0" * 90 + "1e+00092"), ("D2-E101", "0." + "0" * 91 + "1e+00092")):
        body = race(name, 3, token)
        s = post(body); g = get(f"/races/{name}/results")
        print(f"{name}: len(token)={len(token)} POST -> {s[0]} {s[1]}; GET -> {g[0]} {g[2]}")
