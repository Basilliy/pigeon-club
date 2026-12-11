import threading, inspect, time
import psycopg, psycopg_pool
from psycopg import IsolationLevel
from psycopg_pool import ConnectionPool
DSN = "postgresql://postgres@127.0.0.1:55432/postgres?connect_timeout=5"
print("psycopg", psycopg.__version__, "pool", psycopg_pool.__version__)
print("ConnectionPool params:", [p for p in inspect.signature(ConnectionPool.__init__).parameters])
print("has check_connection:", hasattr(ConnectionPool, "check_connection"))
with psycopg.connect(DSN, autocommit=True) as c:
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    c.execute(open('/tmp/critic/schema.sql').read())
    print("schema applied; tables:", [r[0] for r in c.execute("select tablename from pg_tables where schemaname='public' order by 1")])
    c.execute(open('/tmp/critic/schema.sql').read()); print("schema re-applied idempotently")
    for tid in ("T1", "t1", "T1 "):
        r = c.execute("INSERT INTO timer_events (timer_id, seq, type, clock, raw) VALUES (%s, 1, 'arrival', 0, 'x') ON CONFLICT (timer_id, seq) DO NOTHING RETURNING timer_id", (tid,)).fetchone()
        print("insert", repr(tid), "->", r)
    print("power_on NULL clock:", c.execute("INSERT INTO timer_events (timer_id, seq, type, raw) VALUES ('P', 1, 'power_on', 'x') RETURNING seq").fetchone())
    c.execute("INSERT INTO races (race_id, release_at, raw) VALUES ('R', 0, 'x')")
    for v in ("100000.1234567", "999999999999.999999", "1000000000000"):
        try:
            c.execute("DELETE FROM race_distances")
            c.execute("INSERT INTO race_distances VALUES ('R', 'L', %s::numeric)", (v,))
            print("numeric(18,6) <-", v, "stored:", c.execute("select meters from race_distances").fetchone()[0])
        except Exception as e:
            print("numeric(18,6) <-", v, "ERROR:", type(e).__name__, str(e).splitlines()[0])
    try:
        c.execute("INSERT INTO ring_replacements (old_ring, new_ring, raw) VALUES (%s, 'b', 'x')", ("\ud800",))
    except Exception as e:
        print("lone surrogate:", type(e).__name__, str(e)[:80])
    try:
        c.execute("INSERT INTO ring_replacements (old_ring, new_ring, raw) VALUES (%s, 'b', 'x')", ("a\x00b",))
    except Exception as e:
        print("NUL in text:", type(e).__name__, str(e)[:80])
    for v in (-62135596800000000, 253402300799999999):
        print("bigint", c.execute("select %s::bigint", (v,)).fetchone()[0] == v)

pool = ConnectionPool(DSN, min_size=1, max_size=10, timeout=5, check=ConnectionPool.check_connection, open=False)
pool.open(wait=True, timeout=10)

def append(tid, seq, clock, results, i):
    with pool.connection() as conn, conn.transaction():
        row = conn.execute("INSERT INTO timer_events (timer_id, seq, type, clock, raw) VALUES (%s,%s,'arrival',%s,'x') ON CONFLICT (timer_id, seq) DO NOTHING RETURNING timer_id", (tid, seq, clock)).fetchone()
        if row: results[i] = "accepted"; return
        ex = conn.execute("SELECT clock FROM timer_events WHERE timer_id=%s AND seq=%s", (tid, seq)).fetchone()
        results[i] = "missing!" if ex is None else ("duplicate" if ex[0] == clock else "conflict")

def round_(seq, clocks):
    res = [None] * len(clocks); errs = []
    def run(i):
        try: append("C", seq, clocks[i], res, i)
        except Exception as e: errs.append(type(e).__name__ + ": " + str(e).splitlines()[0])
    ts = [threading.Thread(target=run, args=(i,)) for i in range(len(clocks))]
    [t.start() for t in ts]; [t.join() for t in ts]
    from collections import Counter
    return dict(Counter(res)), errs[:2]
print("READ COMMITTED, 20 одночасних однакових x10:", [round_(s, [5]*20) for s in range(10)][:3], "...")
print("READ COMMITTED, 10 одночасних із різним clock:", round_(100, list(range(10))))

# Чи лишається рівень ізоляції на зʼєднанні після повернення в пул
with pool.connection() as conn:
    conn.isolation_level = IsolationLevel.REPEATABLE_READ
    conn.read_only = True
    with conn.transaction():
        conn.execute("select 1")
leaks = 0
for _ in range(5):
    with pool.connection() as conn:
        if conn.isolation_level is not None or conn.read_only: leaks += 1
print("після повернення в пул isolation_level/read_only лишилися на зʼєднанні:", leaks, "із 5 видач")
pool.close()

# REPEATABLE READ + ON CONFLICT DO NOTHING під одночасним повтором
c1 = psycopg.connect(DSN); c2 = psycopg.connect(DSN)
c2.isolation_level = IsolationLevel.REPEATABLE_READ
c2.execute("select 1")             # знімок c2 зафіксовано
c1.execute("INSERT INTO timer_events (timer_id, seq, type, clock, raw) VALUES ('RR', 1, 'arrival', 1, 'x')"); c1.commit()
try:
    r = c2.execute("INSERT INTO timer_events (timer_id, seq, type, clock, raw) VALUES ('RR', 1, 'arrival', 1, 'x') ON CONFLICT (timer_id, seq) DO NOTHING RETURNING timer_id").fetchone()
    print("REPEATABLE READ insert ->", r, "; select ->", c2.execute("select count(*) from timer_events where timer_id='RR'").fetchone())
except Exception as e:
    print("REPEATABLE READ + ON CONFLICT DO NOTHING:", type(e).__name__, str(e).splitlines()[0])
c1.close(); c2.close()
