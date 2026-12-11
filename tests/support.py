"""Helpers shared by tests: moments as integer microseconds, event builders."""

from datetime import UTC, datetime, timedelta

from pigeon.core.model import TimerEvent

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def us(text: str) -> int:
    """ISO 8601 text (no zone means UTC) -> integer microseconds since the epoch."""
    moment = datetime.fromisoformat(text)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return (moment - _EPOCH) // timedelta(microseconds=1)


def day26(hms: str) -> int:
    """Time of day on 2026-06-01 (the plan writes it without a date)."""
    return us(f"2026-06-01T{hms}Z")


def day00(hms: str) -> int:
    """Time of day on 2000-01-01 (the plan writes it as '2000: hh:mm:ss')."""
    return us(f"2000-01-01T{hms}Z")


def power_on(seq: int, timer_id: str = "T1") -> TimerEvent:
    return TimerEvent(timer_id=timer_id, seq=seq, type="power_on")


def clock_check(seq: int, clock: int, true_time: int, timer_id: str = "T1") -> TimerEvent:
    return TimerEvent(
        timer_id=timer_id, seq=seq, type="clock_check", clock=clock, true_time=true_time
    )
