"""V4-6 on the live server, raw sockets (no HTTP library decides anything for us)."""
import socket, subprocess, sys, time
HOST, PORT = "127.0.0.1", 18082

def mem():
    out = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", "pigeon-review2-app-1"], capture_output=True, text=True).stdout.strip()
    return out.split("/")[0].strip()

def event(total, key):
    head = ('{"type":"ring_replaced","old_ring":"BL-%s-a","new_ring":"BL-%s-b"' % (key, key)).encode()
    return head + b" " * (total - len(head) - 1) + b"}"

def recv_all(s, timeout=20):
    s.settimeout(timeout); data = b""
    try:
        while True:
            part = s.recv(65536)
            if not part: break
            data += part
            if b"\r\n\r\n" in data:
                head, _, rest = data.partition(b"\r\n\r\n")
                for line in head.split(b"\r\n"):
                    if line.lower().startswith(b"content-length:") and len(rest) >= int(line.split(b":")[1]):
                        return data
    except (socket.timeout, ConnectionResetError) as e:
        data += b"<<" + type(e).__name__.encode() + b">>"
    return data

def summary(resp):
    head, _, body = resp.partition(b"\r\n\r\n")
    return head.split(b"\r\n")[0].decode(errors="replace") + " | " + body[:80].decode(errors="replace")

def with_length(body_len, declared=None, key="x", send_bytes=None, body=None):
    body = body if body is not None else event(body_len, key)
    s = socket.create_connection((HOST, PORT)); t = time.time()
    s.sendall(b"POST /events HTTP/1.1\r\nHost: x\r\nContent-Length: " + (declared or str(len(body))).encode() + b"\r\n\r\n")
    sent = 0; err = ""
    try:
        view = memoryview(body)[: send_bytes if send_bytes is not None else len(body)]
        while sent < len(view):
            sent += s.send(view[sent:sent + 1 << 20])
    except OSError as e:
        err = f" send stopped after {sent} bytes: {type(e).__name__}"
    r = recv_all(s); s.close()
    return f"{summary(r)} | {time.time() - t:.3f}s{err}"

def chunked(body, piece=65536):
    s = socket.create_connection((HOST, PORT)); t = time.time()
    s.sendall(b"POST /events HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n")
    sent = 0; err = ""
    try:
        for i in range(0, len(body), piece):
            c = body[i:i + piece]; s.sendall(b"%x\r\n" % len(c) + c + b"\r\n"); sent += len(c)
        s.sendall(b"0\r\n\r\n")
    except OSError as e:
        err = f" send stopped after {sent} bytes: {type(e).__name__}"
    r = recv_all(s); s.close()
    return f"{summary(r)} | {time.time() - t:.3f}s{err}"

M = 1_048_576
print("mem at start:", mem())
print("1) CL = 1048576, valid event      :", with_length(M, key="a"))
print("2) CL = 1048577                   :", with_length(M + 1, key="b"))
print("3) same event as 1, 62 bytes      :", with_length(62, key="a", body=b'{"type":"ring_replaced","old_ring":"BL-a-a","new_ring":"BL-a-b"}'))
print("4) chunked 1048576                :", chunked(event(M, "c")))
print("5) chunked 1048577                :", chunked(event(M + 1, "d")))
print("6) CL = 0001048576 (zeros), valid :", with_length(M, declared="0001048576", key="e"))
print("7) CL = 000…0001048577 (40 zeros) :", with_length(M + 1, declared="0" * 40 + "1048577", key="f"))
print("8) CL = 2000 digits               :", with_length(10, declared="9" * 2000, key="g"))
big = bytes(300 * M)
print("9) CL = 300 MiB, body sent fully  :", with_length(0, body=big)); print("   mem:", mem())
print("10) chunked 300 MiB               :", chunked(big, piece=1 << 20)); print("   mem:", mem())
print("11) CL = 300 MiB declared, nothing sent:", with_length(0, declared=str(300 * M), body=b"", send_bytes=0))
# 12) the body of a refused request must not be read as a second request
smuggle = b"GET /healthz HTTP/1.1\r\nHost: x\r\n\r\n"
body = smuggle + b" " * (2 * M - len(smuggle))
s = socket.create_connection((HOST, PORT))
s.sendall(b"POST /events HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % len(body) + body)
s.settimeout(3); data = b""
try:
    while True:
        part = s.recv(65536)
        if not part: break
        data += part
except socket.timeout:
    pass
s.close()
print("12) responses on the connection after a refused 2 MiB body that looks like a request:", data.count(b"HTTP/1.1 "), "|", [l for l in data.split(b"\r\n") if l.startswith(b"HTTP/1.1")])
# 13) 40 parallel oversized uploads while healthz is probed
import threading, urllib.request
lat = []; stop = False
def probe():
    while not stop:
        t0 = time.time()
        try:
            urllib.request.urlopen(f"http://{HOST}:{PORT}/healthz", timeout=3).read(); lat.append(time.time() - t0)
        except Exception:
            lat.append(None)
        time.sleep(0.05)
th = threading.Thread(target=probe); th.start()
res = []
def up(i):
    res.append(chunked(bytes(20 * M), piece=1 << 20)[:40])
ths = [threading.Thread(target=up, args=(i,)) for i in range(40)]
t0 = time.time(); [t.start() for t in ths]; [t.join() for t in ths]; stop = True; th.join()
print("13) 40 parallel chunked 20 MiB uploads:", {r for r in res}, f"in {time.time() - t0:.2f}s; healthz probes ok={sum(l is not None for l in lat)} failed={sum(l is None for l in lat)} slowest={max(l for l in lat if l is not None):.3f}s; mem: {mem()}")
