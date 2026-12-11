"""Guard of the execution model (plan R-14): storage is never called on the event loop."""

import asyncio
from collections.abc import Callable

import httpx
import pytest

from pigeon.storage import LoopGuard, Storage, StorageCalledOnEventLoop

# (method, path, expected status). A step that adds a storage route adds its line here first.
REQUESTS = [
    ("GET", "/healthz", 200),
]


def _on_event_loop() -> bool:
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
        self.calls.append(("ping", _on_event_loop()))


def test_loop_guard_forbids_event_loop() -> None:  # T1.5
    inner = SpyStorage()
    guard = LoopGuard(inner)

    async def call_on_loop() -> None:
        guard.ping()

    with pytest.raises(StorageCalledOnEventLoop):
        asyncio.run(call_on_loop())
    assert inner.calls == []
    guard.ping()  # plain thread, no loop
    assert inner.calls == [("ping", False)]


@pytest.mark.parametrize(("method", "path", "status"), REQUESTS)
def test_routes_call_storage_off_event_loop(
    serve: Callable[[Storage], str], method: str, path: str, status: int
) -> None:  # T1.6 (T7.20, T8.13, T13.10 extend REQUESTS)
    spy = SpyStorage()
    r = httpx.request(method, serve(spy) + path)
    assert r.status_code == status
    assert spy.calls, "the route did not call storage"
    assert not any(on_loop for _, on_loop in spy.calls), spy.calls
