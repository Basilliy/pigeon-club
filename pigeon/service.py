"""Synchronous functions called by the route handlers through `run_in_threadpool` (plan R-14)."""

import json
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pigeon.core.protocol import Token, ranked, render_json, speed_token, to_protocol
from pigeon.core.race import compute_race
from pigeon.core.season import season_reliability
from pigeon.ingest import Invalid, is_identifier, normalize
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


def race_results(storage: Storage, race_id: str) -> ServiceResponse:
    """`GET /races/{race_id}/results`: load, compute, render. Nothing is cached (plan, step 8)."""
    if not is_identifier(race_id):  # no such race can be stored (R-5); the database is not asked
        return ServiceResponse(404, '{"error":"race_not_found"}')
    context = storage.load_race_context(race_id)
    if context is None:
        return ServiceResponse(404, '{"error":"race_not_found"}')
    outcome = compute_race(context.race, context.timer_events, context.replacements)
    return ServiceResponse(200, to_protocol(outcome))


def conflicts(storage: Storage) -> ServiceResponse:
    rows = [
        {"received_at": c.received_at, "kind": c.kind, "key": c.key, "raw": c.raw}
        for c in storage.list_conflicts()
    ]
    return ServiceResponse(200, _json({"conflicts": rows}))


_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_US = 1_000_000


def _time(moment: int) -> str:
    """Integer microseconds -> `YYYY-MM-DDThh:mm:ssZ`; a fraction only when it is not zero."""
    d = _EPOCH + timedelta(microseconds=moment)
    text = f"{d.year:04d}-{d.month:02d}-{d.day:02d}T{d.hour:02d}:{d.minute:02d}:{d.second:02d}"
    fraction = f"{d.microsecond:06d}".rstrip("0")
    return f"{text}.{fraction}Z" if fraction else f"{text}Z"


def _now() -> str:
    return _time((datetime.now(UTC) - _EPOCH) // timedelta(microseconds=1))


def _seconds(microseconds: int) -> Token:
    """Seconds as a JSON number written from the integer, so no float is involved."""
    whole, fraction = divmod(microseconds, _US)
    digits = f"{fraction:06d}".rstrip("0")
    return Token(f"{whole}.{digits}" if digits else str(whole))


def _ok(value: object) -> ServiceResponse:
    return ServiceResponse(200, render_json(value))


def birds(storage: Storage) -> ServiceResponse:
    """`GET /api/v1/birds`: the reliability of every bird, computed from the log on each call."""
    season = storage.load_all()
    rows = season_reliability(season.races, season.timer_events, season.replacements)
    return _ok(
        {
            "as_of": _now(),
            "birds": [
                {
                    "rings": list(r.rings),
                    "starts": r.starts,
                    "finished": r.finished,
                    "not_recorded": r.not_recorded,
                    "unconfirmed": r.unconfirmed,
                    "always_lost": r.always_lost,
                    "races": [
                        {
                            "race_id": s.race_id,
                            "release_at": _time(s.release_at),
                            "ring": s.ring,
                            "status": s.status,
                            "doubtful": s.doubtful,
                        }
                        for s in r.races
                    ],
                }
                for r in rows
            ],
        }
    )


def races_list(storage: Storage) -> ServiceResponse:
    """`GET /api/v1/races`: one line per race, by release time."""
    season = storage.load_all()
    lines: list[tuple[int, str, dict[str, object]]] = []
    for race in season.races:
        outcome = compute_race(race, season.timer_events, season.replacements)
        line: dict[str, object] = {
            "race_id": race.race_id,
            "release_at": _time(race.release_at),
            "entries": len(outcome.entries),
            "finished": sum(e.status == "finished" for e in outcome.entries),
        }
        lines.append((race.release_at, race.race_id, line))
    lines.sort(key=lambda item: item[:2])  # by the moment as an integer, not by its text (V4-8)
    return _ok({"races": [line for _, _, line in lines]})


def race_detail(storage: Storage, race_id: str) -> ServiceResponse:
    """`GET /api/v1/races/{race_id}`: the entries with every status, finished ones first."""
    if not is_identifier(race_id):  # as in `race_results`
        return ServiceResponse(404, '{"error":"race_not_found"}')
    context = storage.load_race_context(race_id)
    if context is None:
        return ServiceResponse(404, '{"error":"race_not_found"}')
    outcome = compute_race(context.race, context.timer_events, context.replacements)
    entries: list[dict[str, object]] = [
        {
            "ring": e.ring,
            "loft_id": e.loft_id,
            "status": e.status,
            "arrival_ring": e.arrival_ring,
            "timer_id": e.timer_id,
            "seq": e.seq,
            "arrived_at": _time(e.arrived_at) if e.arrived_at is not None else None,
            "clock_basis": e.clock_basis,
            "flight_seconds": _seconds(e.flight_us) if e.flight_us is not None else None,
            "speed_m_per_min": Token(speed_token(speed)),
            "doubtful": e.doubtful,
        }
        for e, speed in ranked(outcome)
    ]
    entries += [
        {"ring": e.ring, "loft_id": e.loft_id, "status": e.status}
        for e in outcome.entries
        if e.status != "finished"
    ]
    return _ok(
        {
            "race_id": outcome.race_id,
            "release_at": _time(outcome.release_at),
            "as_of": _now(),
            "entries": entries,
            "anomalies": [
                {
                    "kind": a.kind,
                    "ring": a.ring,
                    "timer_id": a.timer_id,
                    "segment_start_seq": a.segment_start_seq,
                }
                for a in outcome.anomalies
            ],
        }
    )
