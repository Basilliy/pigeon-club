"""Fixtures: the app served over real HTTP from a thread of the test process."""

import os
import socket
import threading
import time
from collections.abc import Callable, Iterator

import psycopg
import pytest
import uvicorn
from psycopg.conninfo import conninfo_to_dict

from pigeon.storage import PostgresStorage, Storage, apply_schema, open_pool
from pigeon.web import create_app

TABLES = "races, race_entries, race_distances, timer_events, ring_replacements, event_conflicts"


def clean_tables(url: str) -> None:
    """Empties every table (plan R-12). Refuses to touch any database but `test-db`."""
    if conninfo_to_dict(url).get("host") != "test-db":
        raise RuntimeError("refusing_to_clean_non_test_db")
    with psycopg.connect(url) as conn:
        apply_schema(conn)
        conn.execute(f"TRUNCATE {TABLES} RESTART IDENTITY".encode())


@pytest.fixture
def serve() -> Iterator[Callable[[Storage], str]]:
    """Returns start(storage) -> base URL. Every started server is stopped after the test."""
    running: list[tuple[uvicorn.Server, threading.Thread, socket.socket]] = []

    def start(storage: Storage) -> str:
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(create_app(storage), log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        deadline = time.monotonic() + 10
        while not server.started:
            if time.monotonic() > deadline:
                raise RuntimeError("test server did not start")
            time.sleep(0.01)
        running.append((server, thread, sock))
        return f"http://127.0.0.1:{sock.getsockname()[1]}"

    yield start
    for server, thread, sock in running:
        server.should_exit = True
        thread.join(10)
        sock.close()


@pytest.fixture
def pg_storage() -> Iterator[PostgresStorage]:
    """Real storage on test-db; every table is empty before the test (R-12)."""
    url = os.environ["TEST_DATABASE_URL"]
    clean_tables(url)
    pool = open_pool(url)
    try:
        yield PostgresStorage(pool)
    finally:
        pool.close()


@pytest.fixture
def db(pg_storage: PostgresStorage) -> Iterator[psycopg.Connection[tuple[object, ...]]]:
    """A plain connection to test-db to look at the tables behind the storage."""
    with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as conn:
        yield conn
