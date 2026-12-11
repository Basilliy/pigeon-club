"""Data types of the core. Moments are integer microseconds since 1970-01-01T00:00:00Z (R-3)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TimerEvent:
    timer_id: str
    seq: int
    type: str  # arrival | power_on | clock_check
    clock: int | None = None
    true_time: int | None = None
    race_id: str | None = None
    ring: str | None = None


@dataclass(frozen=True)
class Known:
    moment: int
    basis: str  # first_segment | check_after | check_before
    check_seq: int | None = None


@dataclass(frozen=True)
class Unknown:
    reason: str  # no_check_in_segment | time_out_of_range


@dataclass(frozen=True)
class RingReplacement:
    old_ring: str
    new_ring: str
