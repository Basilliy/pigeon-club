"""Acceptance: the body of a request -> a normalized event (step 6, R-4 ... R-6, R-10)."""

import json
from collections.abc import Callable
from typing import NoReturn

from pigeon.core.model import (
    Entry,
    Invalid,
    Normalized,
    Race,
    RingReplacement,
    TimerEvent,
)
from pigeon.core.moments import FieldError, parse_moment
from pigeon.core.numbers import MAX_METERS_TOKEN, NumberToken, integer_text, token_to_int

__all__ = ["Invalid", "Normalized", "normalize"]

_MAX_ID_LENGTH = 255
_SEQ_MIN, _SEQ_MAX = -(2**63), 2**63 - 1


class _Bad(Exception):
    """A field of the event cannot be accepted; `args[0]` is the name of the field."""


def _reject_constant(name: str) -> NoReturn:
    raise ValueError(f"{name} is not JSON")


def is_identifier(text: str) -> bool:
    """A string that can be an identifier (R-5): 1..255 characters, no U+0000, encodes to UTF-8."""
    if not 1 <= len(text) <= _MAX_ID_LENGTH or "\x00" in text:
        return False
    try:
        text.encode("utf-8")  # a lone surrogate (`\ud800`) cannot be encoded
    except UnicodeEncodeError:
        return False
    return True


def _identifier(value: object) -> str | None:
    """Opaque identifier (R-5): a string of 1..255 characters, or an integer written as such."""
    if type(value) is NumberToken:
        value = integer_text(value)
    if type(value) is not str:  # also excludes bool, None, list, dict
        return None
    return str(value) if is_identifier(value) else None


def _required_id(obj: dict[str, object], name: str, field: str | None = None) -> str:
    result = _identifier(obj.get(name))
    if result is None:
        raise _Bad(field or name)
    return result


def _seq(obj: dict[str, object]) -> int:
    value = obj.get("seq")
    result = token_to_int(value, _SEQ_MIN, _SEQ_MAX) if type(value) is NumberToken else None
    if result is None:
        raise _Bad("seq")
    return result


class _Warnings:
    """Warning codes in the order of appearance, each once (R-10)."""

    def __init__(self) -> None:
        self.codes: list[str] = []

    def add(self, *codes: str) -> None:
        self.codes.extend(c for c in codes if c not in self.codes)

    def moment(self, obj: dict[str, object], name: str) -> int:
        parsed = parse_moment(obj.get(name))
        if isinstance(parsed, FieldError):
            raise _Bad(name)
        self.add(*parsed[1])
        return parsed[0]


def _race(obj: dict[str, object], warnings: _Warnings) -> Race:
    race_id = _required_id(obj, "race_id")
    release_at = warnings.moment(obj, "release_at")
    raw_entries = obj.get("entries")
    if not isinstance(raw_entries, list):
        raise _Bad("entries")
    entries: list[Entry] = []
    for item in raw_entries:
        if not isinstance(item, dict):
            raise _Bad("entries")
        ring = _required_id(item, "ring", "entries")
        entries.append(Entry(ring, _required_id(item, "loft_id", "entries")))
    raw_distances = obj.get("distances_m")
    if not isinstance(raw_distances, dict):
        raise _Bad("distances_m")
    distances: dict[str, str] = {}
    for loft_id, meters in raw_distances.items():
        # the metres stay the exact text of the number: any exponent, at most 100 characters (R-8)
        if _identifier(loft_id) is None or type(meters) is not NumberToken:
            raise _Bad("distances_m")
        if len(meters) > MAX_METERS_TOKEN:  # R-8: checked before anything is done with the text
            raise _Bad("distances_m")
        distances[loft_id] = str(meters)
    return Race(race_id, release_at, tuple(entries), distances)


def _arrival(obj: dict[str, object], warnings: _Warnings) -> TimerEvent:
    timer_id, seq = _required_id(obj, "timer_id"), _seq(obj)
    clock = warnings.moment(obj, "clock")
    race_id, ring = _identifier(obj.get("race_id")), _identifier(obj.get("ring"))
    if race_id is None:
        warnings.add("arrival_without_race_id")
    if ring is None:
        warnings.add("arrival_without_ring")
    return TimerEvent(timer_id, seq, "arrival", clock=clock, race_id=race_id, ring=ring)


def _power_on(obj: dict[str, object], warnings: _Warnings) -> TimerEvent:
    timer_id, seq = _required_id(obj, "timer_id"), _seq(obj)
    # the clock of a power_on is not used (A-24), but its seq bounds a segment: never reject it
    parsed = parse_moment(obj.get("clock"))
    clock = None
    if isinstance(parsed, FieldError):
        warnings.add("power_on_clock_ignored")
    else:
        clock = parsed[0]
        warnings.add(*parsed[1])
    return TimerEvent(timer_id, seq, "power_on", clock=clock)


def _clock_check(obj: dict[str, object], warnings: _Warnings) -> TimerEvent:
    timer_id, seq = _required_id(obj, "timer_id"), _seq(obj)
    clock, true_time = warnings.moment(obj, "clock"), warnings.moment(obj, "true_time")
    return TimerEvent(timer_id, seq, "clock_check", clock=clock, true_time=true_time)


def _ring_replaced(obj: dict[str, object], warnings: _Warnings) -> RingReplacement:
    return RingReplacement(_required_id(obj, "old_ring"), _required_id(obj, "new_ring"))


_BUILDERS: dict[
    str, Callable[[dict[str, object], _Warnings], Race | TimerEvent | RingReplacement]
] = {
    "race": _race,
    "arrival": _arrival,
    "power_on": _power_on,
    "clock_check": _clock_check,
    "ring_replaced": _ring_replaced,
}


def normalize(body: bytes) -> Normalized | Invalid:
    """Pure: the body of `POST /events` -> a normalized event or the code of the refusal."""
    try:
        # strict UTF-8 first: json.loads on bytes would guess UTF-16 or UTF-32
        text = body.decode("utf-8")
        parsed = json.loads(
            text,
            parse_int=NumberToken,
            parse_float=NumberToken,
            parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError):  # UnicodeDecodeError and JSONDecodeError are ValueErrors
        return Invalid("invalid_json")
    if not isinstance(parsed, dict):
        return Invalid("not_an_object")
    kind = parsed.get("type")
    builder = _BUILDERS.get(kind) if type(kind) is str else None
    if builder is None:
        return Invalid("unknown_type")
    warnings = _Warnings()
    try:
        event = builder(parsed, warnings)
    except _Bad as bad:
        return Invalid(f"invalid_field:{bad.args[0]}")
    return Normalized(event, text, tuple(warnings.codes))
