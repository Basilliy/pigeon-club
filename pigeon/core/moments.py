"""Moments in time (R-3): integer microseconds since 1970-01-01T00:00:00Z, may be negative.

`parse_moment` reads the time of an event (R-4); `format_moment` writes a moment back as text.
"""

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

# 0001-01-01T00:00:00Z and 9999-12-31T23:59:59.999999Z
MIN_US = -62135596800000000
MAX_US = 253402300799999999

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_DAYS_TO_EPOCH = date(1970, 1, 1).toordinal()
_TIME = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})"
    r"(?:\.([0-9]+))?(Z|[+-][0-9]{2}:[0-9]{2})?"
)  # [0-9], not \d: \d accepts digits of other scripts


@dataclass(frozen=True)
class FieldError:
    """The value is not a time (R-4)."""


def parse_moment(value: object) -> tuple[int, tuple[str, ...]] | FieldError:
    """Moment in microseconds and warnings, or FieldError. No zone means UTC (F-1)."""
    if type(value) is not str:  # a NumberToken is a str too, but a number is not a time
        return FieldError()
    match = _TIME.fullmatch(value)
    if match is None:
        return FieldError()
    year, month, day, hour, minute, second = (int(g) for g in match.groups()[:6])
    fraction, zone = match.group(7), match.group(8)
    if not (1 <= year <= 9999 and 1 <= month <= 12 and hour < 24 and minute < 60 and second < 60):
        return FieldError()
    if not 1 <= day <= monthrange(year, month)[1]:
        return FieldError()
    offset_minutes = 0
    if zone not in (None, "Z"):
        assert zone is not None
        zone_hour, zone_minute = int(zone[1:3]), int(zone[4:6])
        if zone_hour > 23 or zone_minute > 59:
            return FieldError()
        offset_minutes = (zone_hour * 60 + zone_minute) * (-1 if zone[0] == "-" else 1)
    days = date(year, month, day).toordinal() - _DAYS_TO_EPOCH
    seconds = days * 86400 + hour * 3600 + minute * 60 + second - offset_minutes * 60
    microseconds = seconds * 1_000_000 + int((fraction or "")[:6].ljust(6, "0"))
    if not MIN_US <= microseconds <= MAX_US:
        return FieldError()
    # the digits after the sixth are dropped, not rounded (R-4)
    return microseconds, ("time_truncated_to_microseconds",) if len(fraction or "") > 6 else ()


def format_moment(us: int) -> str:
    """Integer microseconds -> `YYYY-MM-DDThh:mm:ssZ`; a fraction only when it is not zero."""
    d = _EPOCH + timedelta(microseconds=us)
    text = f"{d.year:04d}-{d.month:02d}-{d.day:02d}T{d.hour:02d}:{d.minute:02d}:{d.second:02d}"
    fraction = f"{d.microsecond:06d}".rstrip("0")
    return f"{text}.{fraction}Z" if fraction else f"{text}Z"
