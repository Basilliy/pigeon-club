"""Synchronous functions called by the route handlers through `run_in_threadpool` (plan R-14)."""

import json
import logging
import re
from dataclasses import dataclass

from pigeon.ingest import Invalid, normalize
from pigeon.storage import AppendResult, Storage

log = logging.getLogger("pigeon")

_PLAIN = re.compile(r"[A-Za-z0-9_.:#/-]+")


@dataclass(frozen=True)
class ServiceResponse:
    status: int
    body: str  # ready JSON text


def _json(value: object) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def _quoted(text: str) -> str:
    """A value for a log line: identifiers come from the sender, so a newline must not pass."""
    return text if _PLAIN.fullmatch(text) else json.dumps(text, ensure_ascii=False)


def health(storage: Storage) -> ServiceResponse:
    storage.ping()
    return ServiceResponse(200, '{"status":"ok"}')


def ingest_event(storage: Storage, body: bytes) -> ServiceResponse:
    """The body of `POST /events` -> normalize -> append -> the answer of plan R-9."""
    normalized = normalize(body)
    if isinstance(normalized, Invalid):
        log.warning("event_invalid status=400 reason=%s", _quoted(normalized.reason))
        return ServiceResponse(400, _json({"status": "invalid", "reason": normalized.reason}))
    result = storage.append(normalized)
    if result is AppendResult.DUPLICATE:
        return ServiceResponse(200, '{"status":"duplicate"}')
    if result is AppendResult.CONFLICT:
        kind = "race" if len(normalized.key()) == 1 else "timer_event"
        key = "#".join(str(part) for part in normalized.key())
        log.warning("event_conflict status=200 kind=%s key=%s", kind, _quoted(key))
        return ServiceResponse(200, '{"status":"conflict"}')
    for code in normalized.warnings:
        log.warning("event_warning status=200 code=%s", code)
    answer: dict[str, object] = {"status": "accepted"}
    if normalized.warnings:
        answer["warnings"] = list(normalized.warnings)
    return ServiceResponse(200, _json(answer))


def conflicts(storage: Storage) -> ServiceResponse:
    rows = [
        {"received_at": c.received_at, "kind": c.kind, "key": c.key, "raw": c.raw}
        for c in storage.list_conflicts()
    ]
    return ServiceResponse(200, _json({"conflicts": rows}))
