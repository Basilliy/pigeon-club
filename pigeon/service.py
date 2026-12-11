"""Synchronous functions called by the route handlers through `run_in_threadpool` (plan R-14)."""

from dataclasses import dataclass

from pigeon.storage import Storage


@dataclass(frozen=True)
class ServiceResponse:
    status: int
    body: str  # ready JSON text


def health(storage: Storage) -> ServiceResponse:
    storage.ping()
    return ServiceResponse(200, '{"status":"ok"}')
