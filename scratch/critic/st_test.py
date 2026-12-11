import inspect, json, threading, time, sys
import starlette, uvicorn, anyio, httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from starlette.routing import Route
print("starlette", starlette.__version__, "uvicorn", uvicorn.__version__)
print("Request.body is coroutine function:", inspect.iscoroutinefunction(Request.body))
print("Starlette.__init__ params:", list(inspect.signature(Starlette.__init__).parameters))
print("has on_event:", hasattr(Starlette, "on_event"), "add_event_handler:", hasattr(Starlette, "add_event_handler"))

seen = {}
def sync_naive(request: Request):
    b = request.body()            # як на діаграмі 4.1 архітектури
    seen["naive_type"] = type(b).__name__
    try:
        b.close()
    except Exception:
        pass
    return Response(content=json.dumps({"type": type(b).__name__}), media_type="application/json")

def sync_from_thread(request: Request):
    b = anyio.from_thread.run(request.body)
    return Response(content=json.dumps({"len": len(b), "thread": threading.current_thread().name}), media_type="application/json")

async def async_handler(request: Request):
    b = await request.body()
    return Response(content=json.dumps({"len": len(b), "thread": threading.current_thread().name}), media_type="application/json")

def results(request: Request):
    rid = request.path_params["race_id"]
    return Response(content=json.dumps({"race_id": rid}), media_type="application/json")

def boom(request: Request):
    raise RuntimeError("x")

def h404(request, exc): return JSONResponse({"error": "not_found"}, status_code=404)
def h405(request, exc): return JSONResponse({"error": "method_not_allowed"}, status_code=405)
def h500(request, exc): return JSONResponse({"status": "error"}, status_code=500)

app = Starlette(routes=[
    Route("/naive", sync_naive, methods=["POST"]),
    Route("/ft", sync_from_thread, methods=["POST"]),
    Route("/async", async_handler, methods=["POST"]),
    Route("/races/{race_id}/results", results, methods=["GET"]),
    Route("/boom", boom, methods=["GET"]),
], exception_handlers={404: h404, 405: h405, 500: h500})

config = uvicorn.Config(app, host="127.0.0.1", port=18099, log_level="warning")
server = uvicorn.Server(config)
t = threading.Thread(target=server.run, daemon=True); t.start()
for _ in range(100):
    if server.started: break
    time.sleep(0.05)
base = "http://127.0.0.1:18099"
with httpx.Client() as c:
    r = c.post(base + "/naive", content=b'{"a":1}'); print("sync def + request.body():", r.status_code, r.text)
    r = c.post(base + "/ft", content=b'{"a":1}'); print("sync def + anyio.from_thread.run(request.body):", r.status_code, r.text)
    r = c.post(base + "/async", content=b'{"a":1}'); print("async def + await:", r.status_code, r.text)
    r = c.post(base + "/ft", content=b'{"a":1}', headers={"content-type": "text/plain"}); print("text/plain:", r.status_code, r.text)
    import urllib.request
    req = urllib.request.Request(base + "/ft", data=b'{"a":1}', method="POST"); req.add_unredirected_header("Content-Type", "")
    for path in ["/races/R%201/results", "/races/%D0%A0-1/results", "/races/A%2FB/results", "/races/A/B/results", "/races/R1/results/", "/races//results"]:
        r = c.get(base + path); print("GET", path, "->", r.status_code, r.text[:80], dict(r.headers).get("location",""))
    r = c.get(base + "/nope"); print("404:", r.status_code, r.headers.get("content-type"), r.text)
    r = c.get(base + "/naive"); print("405:", r.status_code, r.headers.get("content-type"), r.text)
    r = c.get(base + "/boom"); print("500:", r.status_code, r.headers.get("content-type"), r.text)
    r = c.post(base + "/events/", content=b'{}'); print("POST /events/ (no such route here):", r.status_code)
from anyio import to_thread
async def lim(): return to_thread.current_default_thread_limiter().total_tokens
print("threadpool tokens:", anyio.run(lim))
server.should_exit = True; t.join(5)
