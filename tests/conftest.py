"""Fixtures: the app served over real HTTP from a thread of the test process."""

import os
import socket
import threading
import time
from collections.abc import Callable, Iterator

import pytest
import uvicorn

from pigeon.storage import PostgresStorage, Storage, open_pool
from pigeon.web import create_app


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
    """Real storage on test-db."""
    pool = open_pool(os.environ["TEST_DATABASE_URL"])
    try:
        yield PostgresStorage(pool)
    finally:
        pool.close()
