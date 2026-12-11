import json, threading, urllib.request, collections, sys
BASE = "http://localhost:18081"
def post(text):
    req = urllib.request.Request(BASE + "/events", data=text.encode(), method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode()
bad = 0
for rnd in range(15):
    rid = f"PAR-{rnd}"
    variants = []
    for k in range(16):
        entries = [{"ring": f"PAR-{rnd}-B{i}", "loft_id": "L"} for i in range(k + 1)]   # each variant has a different number of entries
        variants.append(json.dumps({"type": "race", "race_id": rid, "release_at": f"2026-08-01T06:00:{k:02d}Z", "entries": entries, "distances_m": {"L": 1000 + k}}))
    out = [None] * 16
    barrier = threading.Barrier(16)
    def w(i):
        barrier.wait(); out[i] = post(variants[i])
    ts = [threading.Thread(target=w, args=(i,)) for i in range(16)]
    [t.start() for t in ts]; [t.join() for t in ts]
    c = collections.Counter(b for _, b in out)
    winner = [i for i, (_, b) in enumerate(out) if "accepted" in b]
    with urllib.request.urlopen(f"{BASE}/api/v1/races/{rid}") as r:
        d = json.loads(r.read())
    ok = len(winner) == 1 and c['{"status":"conflict"}'] == 15 and len(d["entries"]) == winner[0] + 1 and d["release_at"].endswith(f":{winner[0]:02d}Z")
    bad += not ok
    # same key timer events with identical and different content at once
    body_same = json.dumps({"type": "arrival", "timer_id": f"PAR-T{rnd}", "seq": 1, "clock": "2026-08-01T07:00:00Z", "race_id": rid, "ring": f"PAR-{rnd}-B0"})
    out2 = [None] * 24
    barrier2 = threading.Barrier(24)
    def w2(i):
        barrier2.wait(); out2[i] = post(body_same if i < 12 else body_same.replace("07:00:00", f"07:00:{i:02d}"))
    ts = [threading.Thread(target=w2, args=(i,)) for i in range(24)]
    [t.start() for t in ts]; [t.join() for t in ts]
    c2 = collections.Counter(b for _, b in out2)
    ok2 = c2['{"status":"accepted"}'] == 1 and all(s == 200 for s, _ in out2)
    bad += not ok2
    print(rnd, "race:", dict(c), "winner", winner, "entries stored", len(d["entries"]), "OK" if ok else "BAD", "| timer:", dict(c2), "OK" if ok2 else "BAD")
print("BAD rounds:", bad)
