"""Guard of the execution model (plan R-14): storage is never called on the event loop."""

import asyncio
from collections.abc import Callable

import httpx
import pytest

from pigeon.storage import LoopGuard, Storage, StorageCalledOnEventLoop
from tests.fakes import SpyStorage

# (method, path, body, expected status, expected text or None). A step that adds a storage route
# adds its line here first.
CHECK_EVENT = b'{"type":"ring_replaced","old_ring":"CHK-A","new_ring":"CHK-B"}'
REQUESTS: list[tuple[str, str, bytes | None, int, str | None]] = [
    ("GET", "/healthz", None, 200, None),
    ("POST", "/events", CHECK_EVENT, 200, None),  # T7.20
    ("GET", "/api/v1/conflicts", None, 200, None),  # T7.20
    # T8.13: the spy says "no such race"; the body tells a real route from the 404 of no route
    ("GET", "/races/R1/results", None, 404, '{"error":"race_not_found"}'),
    # T13.10: `load_all` answers with an empty club, `load_race_context` with "no such race"
    ("GET", "/api/v1/races", None, 200, '{"races":[]}'),
    ("GET", "/api/v1/races/R1", None, 404, '{"error":"race_not_found"}'),
    ("GET", "/api/v1/birds", None, 200, None),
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


@pytest.mark.parametrize(("method", "path", "body", "status", "text"), REQUESTS)
def test_routes_call_storage_off_event_loop(
    serve: Callable[[Storage], str],
    method: str,
    path: str,
    body: bytes | None,
    status: int,
    text: str | None,
) -> None:  # T1.6, T7.20 (T8.13, T13.10 extend REQUESTS)
    spy = SpyStorage()
    r = httpx.request(method, serve(spy) + path, content=body)
    assert r.status_code == status
    if text is not None:
        assert r.text == text
    assert spy.calls, "the route did not call storage"
    assert not any(on_loop for _, on_loop in spy.calls), spy.calls
