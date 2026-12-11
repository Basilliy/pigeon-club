"""Storage of events. Synchronous: runs only in worker threads, never on the event loop."""

import asyncio
import enum
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import psycopg
import psycopg_pool

from pigeon.core.model import (
    Entry,
    Normalized,
    Race,
    RaceContext,
    RingReplacement,
    SeasonContext,
    TimerEvent,
    content_of,
)

_SCHEMA_LOCK = 7243001  # arbitrary constant: the same in every process


class StorageUnavailable(Exception):
    """The database is unreachable or did not answer in time (HTTP 503)."""


class StorageCalledOnEventLoop(Exception):
    """A storage method was called on the event loop thread (a violation of plan R-14)."""


class AppendResult(enum.Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    CONFLICT = "conflict"


@dataclass(frozen=True)
class ConflictRow:
    """A rejected event whose key was taken by an event with other content (A-12)."""

    received_at: str  # UTC, ISO 8601 with microseconds
    kind: str  # race | timer_event
    key: str
    raw: str


class Storage(Protocol):
    def ping(self) -> None: ...
    def append(self, event: Normalized) -> AppendResult: ...
    def load_race_context(self, race_id: str) -> RaceContext | None: ...
    def load_all(self) -> SeasonContext: ...
    def list_conflicts(self) -> list[ConflictRow]: ...


def open_pool(url: str) -> psycopg_pool.ConnectionPool[Any]:
    """Pool whose every wait is at most 5 s (plan R-9)."""
    pool = psycopg_pool.ConnectionPool(
        url,
        min_size=1,
        max_size=10,
        timeout=5,
        check=psycopg_pool.ConnectionPool.check_connection,
        kwargs={"connect_timeout": 5, "options": "-c statement_timeout=5000"},
        open=False,
    )
    try:
        pool.open(wait=True, timeout=5)
    except psycopg_pool.PoolTimeout as e:
        pool.close()
        raise StorageUnavailable from e
    return pool


def apply_schema(conn: psycopg.Connection[Any]) -> None:
    """Creates the tables (idempotent). The lock keeps two processes from creating them at once."""
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (_SCHEMA_LOCK,))
        conn.execute(sql.encode())  # bytes: the file is not a literal, so it is not a LiteralString


Conn = psycopg.Connection[Any]


class PostgresStorage:
    def __init__(self, pool: psycopg_pool.ConnectionPool[Any]) -> None:
        self._pool = pool

    def ping(self) -> None:
        try:
            with self._pool.connection() as conn:
                conn.execute("SELECT 1")
        except (psycopg.OperationalError, psycopg_pool.PoolTimeout) as e:
            raise StorageUnavailable from e

    def append(self, event: Normalized) -> AppendResult:
        """Adds the event, or tells that its key is taken (A-12: the first event stands).

        Atomic on the unique key of the database: INSERT ... ON CONFLICT DO NOTHING says at once
        whether the row is new. A repeat that arrives while the first one is still being written
        waits for its COMMIT, then reads the finished row. READ COMMITTED is enough for that.
        """
        try:
            with self._pool.connection() as conn, conn.transaction():
                match event.event:
                    case Race() as race:
                        return _append_race(conn, race, event.raw)
                    case TimerEvent() as timer:
                        return _append_timer_event(conn, timer, event.raw)
                    case RingReplacement() as replacement:
                        return _append_replacement(conn, replacement, event.raw)
        except (psycopg.OperationalError, psycopg_pool.PoolTimeout) as e:
            raise StorageUnavailable from e

    def load_race_context(self, race_id: str) -> RaceContext | None:
        """Everything `compute_race` needs for one race, from one snapshot; None: no such race.

        Reads the race with its entries (by `position`) and distances, the arrivals of this
        race, the clock events (`power_on`, `clock_check`) of the timers that have such an
        arrival (they carry no `race_id`), and all ring replacements (plan, step 8; ADR-4).
        """
        try:
            with self._pool.connection() as conn, conn.transaction():
                # first statement of the transaction; it ends with the transaction, so the
                # connection goes back to the pool in its default state
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                head = conn.execute(
                    "SELECT release_at FROM races WHERE race_id = %s", (race_id,)
                ).fetchone()
                if head is None:
                    return None
                entries = conn.execute(
                    "SELECT ring, loft_id FROM race_entries WHERE race_id = %s ORDER BY position",
                    (race_id,),
                ).fetchall()
                distances = conn.execute(
                    "SELECT loft_id, meters FROM race_distances WHERE race_id = %s", (race_id,)
                ).fetchall()
                events = conn.execute(
                    "SELECT timer_id, seq, type, clock, true_time, race_id, ring FROM timer_events"
                    " WHERE (type = 'arrival' AND race_id = %(race)s)"
                    " OR (type IN ('power_on', 'clock_check') AND timer_id IN"
                    "   (SELECT timer_id FROM timer_events"
                    "    WHERE type = 'arrival' AND race_id = %(race)s))"
                    " ORDER BY timer_id, seq",
                    {"race": race_id},
                ).fetchall()
                replacements = conn.execute(
                    "SELECT old_ring, new_ring FROM ring_replacements ORDER BY old_ring, new_ring"
                ).fetchall()
        except (psycopg.OperationalError, psycopg_pool.PoolTimeout) as e:
            raise StorageUnavailable from e
        race = Race(
            race_id, head[0], tuple(Entry(r, ln) for r, ln in entries), dict(distances)
        )
        return RaceContext(
            race,
            tuple(TimerEvent(*row) for row in events),
            tuple(RingReplacement(*row) for row in replacements),
        )

    def load_all(self) -> SeasonContext:
        """Every race, timer event and replacement from one snapshot (plan, step 13).

        Reads whole tables: the club has tens of races. Replace it by a cache keyed on the last
        `received_at` when a request gets slow (architecture, section 12, item 1).
        """
        try:
            with self._pool.connection() as conn, conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                heads = conn.execute("SELECT race_id, release_at FROM races").fetchall()
                entries = conn.execute(
                    "SELECT race_id, ring, loft_id FROM race_entries ORDER BY race_id, position"
                ).fetchall()
                distances = conn.execute(
                    "SELECT race_id, loft_id, meters FROM race_distances"
                ).fetchall()
                events = conn.execute(
                    "SELECT timer_id, seq, type, clock, true_time, race_id, ring FROM timer_events"
                    " ORDER BY timer_id, seq"
                ).fetchall()
                replacements = conn.execute(
                    "SELECT old_ring, new_ring FROM ring_replacements ORDER BY old_ring, new_ring"
                ).fetchall()
        except (psycopg.OperationalError, psycopg_pool.PoolTimeout) as e:
            raise StorageUnavailable from e
        entries_by_race: dict[str, list[Entry]] = {}
        for race_id, ring, loft_id in entries:
            entries_by_race.setdefault(race_id, []).append(Entry(ring, loft_id))
        distances_by_race: dict[str, dict[str, str]] = {}
        for race_id, loft_id, meters in distances:
            distances_by_race.setdefault(race_id, {})[loft_id] = meters
        races = tuple(
            Race(
                race_id,
                release_at,
                tuple(entries_by_race.get(race_id, ())),
                distances_by_race.get(race_id, {}),
            )
            for race_id, release_at in sorted(heads)
        )
        return SeasonContext(
            races,
            tuple(TimerEvent(*row) for row in events),
            tuple(RingReplacement(*row) for row in replacements),
        )

    def list_conflicts(self) -> list[ConflictRow]:
        try:
            with self._pool.connection() as conn:
                rows = conn.execute(
                    "SELECT to_char(received_at AT TIME ZONE 'UTC',"
                    " 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"Z\"'), kind, key_text, raw"
                    " FROM event_conflicts ORDER BY id"
                ).fetchall()
        except (psycopg.OperationalError, psycopg_pool.PoolTimeout) as e:
            raise StorageUnavailable from e
        return [ConflictRow(*row) for row in rows]


def _record_conflict(conn: Conn, kind: str, key: str, raw: str) -> AppendResult:
    sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    conn.execute(
        "INSERT INTO event_conflicts (kind, key_text, raw, raw_sha256) VALUES (%s, %s, %s, %s)"
        " ON CONFLICT (kind, key_text, raw_sha256) DO NOTHING",
        (kind, key, raw, sha),
    )
    return AppendResult.CONFLICT


def _append_race(conn: Conn, race: Race, raw: str) -> AppendResult:
    inserted = conn.execute(
        "INSERT INTO races (race_id, release_at, raw) VALUES (%s, %s, %s)"
        " ON CONFLICT (race_id) DO NOTHING RETURNING race_id",
        (race.race_id, race.release_at, raw),
    ).fetchone()
    if inserted is not None:
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO race_entries (race_id, position, ring, loft_id)"
                " VALUES (%s, %s, %s, %s)",
                [(race.race_id, i, e.ring, e.loft_id) for i, e in enumerate(race.entries)],
            )
            cur.executemany(
                "INSERT INTO race_distances (race_id, loft_id, meters) VALUES (%s, %s, %s)",
                [(race.race_id, loft, meters) for loft, meters in race.distances.items()],
            )
        return AppendResult.ACCEPTED
    row = conn.execute(
        "SELECT release_at FROM races WHERE race_id = %s", (race.race_id,)
    ).fetchone()
    assert row is not None  # rows are never deleted (invariant 7)
    release_at: int = row[0]
    entries = conn.execute(
        "SELECT ring, loft_id FROM race_entries WHERE race_id = %s ORDER BY position",
        (race.race_id,),
    ).fetchall()
    distances = conn.execute(
        "SELECT loft_id, meters FROM race_distances WHERE race_id = %s", (race.race_id,)
    ).fetchall()
    stored = Race(
        race.race_id, release_at, tuple(Entry(r, ln) for r, ln in entries), dict(distances)
    )
    if content_of(stored) == content_of(race):
        return AppendResult.DUPLICATE
    return _record_conflict(conn, "race", race.race_id, raw)


def _append_timer_event(conn: Conn, e: TimerEvent, raw: str) -> AppendResult:
    inserted = conn.execute(
        "INSERT INTO timer_events (timer_id, seq, type, clock, true_time, race_id, ring, raw)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (timer_id, seq) DO NOTHING RETURNING timer_id",
        (e.timer_id, e.seq, e.type, e.clock, e.true_time, e.race_id, e.ring, raw),
    ).fetchone()
    if inserted is not None:
        return AppendResult.ACCEPTED
    row = conn.execute(
        "SELECT type, clock, true_time, race_id, ring FROM timer_events"
        " WHERE timer_id = %s AND seq = %s",
        (e.timer_id, e.seq),
    ).fetchone()
    assert row is not None  # rows are never deleted (invariant 7)
    stored = TimerEvent(e.timer_id, e.seq, *row)
    if content_of(stored) == content_of(e):
        return AppendResult.DUPLICATE
    return _record_conflict(conn, "timer_event", f"{e.timer_id}#{e.seq}", raw)


def _append_replacement(conn: Conn, r: RingReplacement, raw: str) -> AppendResult:
    inserted = conn.execute(
        "INSERT INTO ring_replacements (old_ring, new_ring, raw) VALUES (%s, %s, %s)"
        " ON CONFLICT (old_ring, new_ring) DO NOTHING RETURNING old_ring",
        (r.old_ring, r.new_ring, raw),
    ).fetchone()
    # the key is the whole content, so a taken key is always a repeat
    return AppendResult.ACCEPTED if inserted is not None else AppendResult.DUPLICATE


class LoopGuard:
    """Wraps a storage and forbids calling it on the event loop thread."""

    def __init__(self, inner: Storage) -> None:
        self._inner = inner

    def ping(self) -> None:
        _forbid_event_loop("ping")
        self._inner.ping()

    def append(self, event: Normalized) -> AppendResult:
        _forbid_event_loop("append")
        return self._inner.append(event)

    def load_race_context(self, race_id: str) -> RaceContext | None:
        _forbid_event_loop("load_race_context")
        return self._inner.load_race_context(race_id)

    def load_all(self) -> SeasonContext:
        _forbid_event_loop("load_all")
        return self._inner.load_all()

    def list_conflicts(self) -> list[ConflictRow]:
        _forbid_event_loop("list_conflicts")
        return self._inner.list_conflicts()


def _forbid_event_loop(method: str) -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return  # worker thread: there is no event loop
    raise StorageCalledOnEventLoop(method)
