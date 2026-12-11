"""True time of an arrival from the clock events of one timer (F-9 ... F-12, A-1, A-2, A-4)."""

from collections.abc import Iterable

from pigeon.core.model import Known, TimerEvent, Unknown
from pigeon.core.moments import MAX_US, MIN_US


def segment_checks(
    clock_events: Iterable[TimerEvent], seq: int
) -> tuple[int | None, list[TimerEvent]]:
    """Segment of the arrival `seq`: (seq of the power_on that began it or None, its checks).

    The segment lies between the nearest `power_on` before `seq` and the nearest one after it. A
    check without `clock` or `true_time` cannot give an offset and is dropped (the database never
    holds one).
    """
    events = list(clock_events)
    power_ons = [e.seq for e in events if e.type == "power_on"]
    lower = max((p for p in power_ons if p < seq), default=None)
    upper = min((p for p in power_ons if p > seq), default=None)
    checks = [
        e
        for e in events
        if e.type == "clock_check"
        and e.clock is not None
        and e.true_time is not None
        and (lower is None or e.seq > lower)
        and (upper is None or e.seq < upper)
    ]
    return lower, checks


def true_time(clock_events: Iterable[TimerEvent], seq: int, clock: int) -> Known | Unknown:
    """Pure and total: never raises, does not rely on the order of `clock_events`.

    The offset comes from the nearest check after the arrival, else from the nearest one before.
    """
    lower, checks = segment_checks(clock_events, seq)
    after = min((e for e in checks if e.seq > seq), key=lambda e: e.seq, default=None)
    before = max((e for e in checks if e.seq < seq), key=lambda e: e.seq, default=None)
    check = after or before
    if check is None:
        if lower is not None:
            return Unknown("no_check_in_segment")
        moment, basis, check_seq = clock, "first_segment", None
    else:
        assert check.clock is not None and check.true_time is not None  # filtered above
        moment = clock + (check.true_time - check.clock)
        basis, check_seq = ("check_after" if check is after else "check_before"), check.seq
    if not MIN_US <= moment <= MAX_US:
        return Unknown("time_out_of_range")
    return Known(moment, basis, check_seq)
