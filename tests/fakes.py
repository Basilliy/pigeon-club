"""Substitutes for tests (spec 3.8): storages (down, broken, spy) and a scripted HTTP server."""

import asyncio
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pigeon.core.model import Normalized, RaceContext, SeasonContext
from pigeon.storage import AppendResult, ConflictRow, StorageUnavailable


class DownStorage:
    """Storage that reports 'unavailable' for every call."""

    def ping(self) -> None:
        raise StorageUnavailable

    def append(self, event: Normalized) -> AppendResult:
        raise StorageUnavailable

    def load_race_context(self, race_id: str) -> RaceContext | None:
        raise StorageUnavailable

    def load_all(self) -> SeasonContext:
        raise StorageUnavailable

    def list_conflicts(self) -> list[ConflictRow]:
        raise StorageUnavailable


class BrokenStorage:
    """Storage that fails with an arbitrary error on every call."""

    def ping(self) -> None:
        raise RuntimeError("broken")

    def append(self, event: Normalized) -> AppendResult:
        raise RuntimeError("broken")

    def load_race_context(self, race_id: str) -> RaceContext | None:
        raise RuntimeError("broken")

    def load_all(self) -> SeasonContext:
        raise RuntimeError("broken")

    def list_conflicts(self) -> list[ConflictRow]:
        raise RuntimeError("broken")


def on_event_loop() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


class SpyStorage:
    """Successful storage that records, per call, whether the calling thread runs an event loop."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, bool]] = []

    def ping(self) -> None:
        self.calls.append(("ping", on_event_loop()))

    def append(self, event: Normalized) -> AppendResult:
        self.calls.append(("append", on_event_loop()))
        return AppendResult.ACCEPTED

    def load_race_context(self, race_id: str) -> RaceContext | None:
        self.calls.append(("load_race_context", on_event_loop()))
        return None  # no such race

    def load_all(self) -> SeasonContext:
        self.calls.append(("load_all", on_event_loop()))
        return SeasonContext((), (), ())  # an empty club

    def list_conflicts(self) -> list[ConflictRow]:
        self.calls.append(("list_conflicts", on_event_loop()))
        return []


class ScriptedServer:
    """A real HTTP server on a free port for the simulator tests.

    `script(method, path, body, n)` gets the request and its number (from 1) and returns
    (status, body bytes), or None to drop the connection without an answer.
    Every request is recorded in `requests` as (method, path, body).
    """

    def __init__(
        self, script: Callable[[str, str, bytes, int], tuple[int, bytes] | None]
    ) -> None:
        self.requests: list[tuple[str, str, bytes]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                outer.requests.append((self.command, self.path, body))
                reply = script(self.command, self.path, body, len(outer.requests))
                if reply is None:
                    self.close_connection = True
                    return
                status, payload = reply
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = _handle
            do_POST = _handle

            def log_message(self, format: str, *args: object) -> None:
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> ScriptedServer:
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(10)
