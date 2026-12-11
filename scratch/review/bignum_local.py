import sys, time
sys.path.insert(0, "/home/claude/pigeon-club")
from pigeon.core.numbers import meters_value, number_key
from pigeon.core.protocol import speed_token
for n in (100_000, 200_000, 400_000, 800_000):
    token = "1." + "7" * n
    t0 = time.perf_counter(); m = meters_value(token); t1 = time.perf_counter()
    speed = m * 60_000_000 / 4_800_000_001; t2 = time.perf_counter()
    tok = speed_token(speed); t3 = time.perf_counter()
    k = number_key(token); t4 = time.perf_counter()
    print(f"digits={n} meters_value={t1-t0:.2f}s speed={t2-t1:.2f}s token={t3-t2:.2f}s number_key={t4-t3:.3f}s total={t3-t0:.2f}s", flush=True)
