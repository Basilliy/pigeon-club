"""Substitute storages for tests (spec 3.8): unavailable, broken and a spy for the loop guard."""

import asyncio

from pigeon.core.model import Normalized, RaceContext
from pigeon.storage import AppendResult, ConflictRow, StorageUnavailable


class DownStorage:
    """Storage that reports 'unavailable' for every call."""

    def ping(self) -> None:
        raise StorageUnavailable

    def append(self, event: Normalized) -> AppendResult:
        raise StorageUnavailable

    def load_race_context(self, race_id: str) -> RaceContext | None:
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

    def list_conflicts(self) -> list[ConflictRow]:
        self.calls.append(("list_conflicts", on_event_loop()))
        return []
