import json, urllib.request, urllib.error, urllib.parse
BASE = "http://localhost:18082"
def req(method, path, data=None):
    r = urllib.request.Request(BASE + path, data=data, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as x: return x.status, x.read().decode()[:90]
    except urllib.error.HTTPError as e: return e.code, e.read().decode()[:90]
for name, rid in (("255 emoji", "😀" * 255), ("256 emoji", "😀" * 256), ("255 ascii", "i" * 255), ("with slash", "ID/with/slash"), ("space and %", "a b%c?d#e"), ("kyr", "Перегони-1")):
    body = json.dumps({"type": "race", "race_id": rid, "release_at": "2026-06-01T06:00:00Z", "entries": [{"ring": rid, "loft_id": rid}], "distances_m": {rid: 60000}}, ensure_ascii=False).encode()
    p = req("POST", "/events", body)
    a = json.dumps({"type": "arrival", "timer_id": rid, "seq": 1, "clock": "2026-06-01T07:00:00Z", "race_id": rid, "ring": rid}, ensure_ascii=False).encode()
    pa = req("POST", "/events", a)
    q = urllib.parse.quote(rid, safe="")
    g = req("GET", f"/races/{q}/results"); d = req("GET", f"/api/v1/races/{q}")
    print(f"{name}: POST race {p[0]} {p[1][:50]} | arrival {pa[0]} {pa[1][:45]} | results {g[0]} len-ok={g[1][:2]!r}…{g[1][-28:]!r} | detail {d[0]}")
for path in ("/races/a%00b/results", "/api/v1/races/a%00", "/races/%00/results", "/api/v1/races/" + "a" * 256, "/races/" + "%F0%9F%98%80" * 256 + "/results", "/api/v1/races/", "/races//results", "/races/%ED%A0%80/results"):
    print(path[:40], "->", req("GET", path))
