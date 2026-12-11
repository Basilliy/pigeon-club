"""Storage of events. Synchronous: runs only in worker threads, never on the event loop."""

import asyncio
from pathlib import Path
from typing import Any, Protocol

import psycopg
import psycopg_pool

_SCHEMA_LOCK = 7243001  # arbitrary constant: the same in every process


class StorageUnavailable(Exception):
    """The database is unreachable or did not answer in time (HTTP 503)."""


class StorageCalledOnEventLoop(Exception):
    """A storage method was called on the event loop thread (a violation of plan R-14)."""


class Storage(Protocol):
    def ping(self) -> None: ...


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


class PostgresStorage:
    def __init__(self, pool: psycopg_pool.ConnectionPool[Any]) -> None:
        self._pool = pool

    def ping(self) -> None:
        try:
            with self._pool.connection() as conn:
                conn.execute("SELECT 1")
        except (psycopg.OperationalError, psycopg_pool.PoolTimeout) as e:
            raise StorageUnavailable from e


class LoopGuard:
    """Wraps a storage and forbids calling it on the event loop thread."""

    def __init__(self, inner: Storage) -> None:
        self._inner = inner

    def ping(self) -> None:
        _forbid_event_loop("ping")
        self._inner.ping()


def _forbid_event_loop(method: str) -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return  # worker thread: there is no event loop
    raise StorageCalledOnEventLoop(method)
