"""Guard of the execution model (plan R-14): storage is never called on the event loop."""

import asyncio
from collections.abc import Callable

import httpx
import pytest

from pigeon.storage import LoopGuard, Storage, StorageCalledOnEventLoop
from tests.fakes import SpyStorage

# (method, path, body, expected status). A step that adds a storage route adds its line here first.
CHECK_EVENT = b'{"type":"ring_replaced","old_ring":"CHK-A","new_ring":"CHK-B"}'
REQUESTS: list[tuple[str, str, bytes | None, int]] = [
    ("GET", "/healthz", None, 200),
    ("POST", "/events", CHECK_EVENT, 200),  # T7.20
    ("GET", "/api/v1/conflicts", None, 200),  # T7.20
]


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


@pytest.mark.parametrize(("method", "path", "body", "status"), REQUESTS)
def test_routes_call_storage_off_event_loop(
    serve: Callable[[Storage], str], method: str, path: str, body: bytes | None, status: int
) -> None:  # T1.6, T7.20 (T8.13, T13.10 extend REQUESTS)
    spy = SpyStorage()
    r = httpx.request(method, serve(spy) + path, content=body)
    assert r.status_code == status
    assert spy.calls, "the route did not call storage"
    assert not any(on_loop for _, on_loop in spy.calls), spy.calls
