"""Data types of the core. Moments are integer microseconds since 1970-01-01T00:00:00Z (R-3)."""

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction

from pigeon.core.numbers import number_key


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


@dataclass(frozen=True)
class Entry:
    ring: str
    loft_id: str


@dataclass(frozen=True)
class Race:
    race_id: str
    release_at: int
    entries: tuple[Entry, ...]
    distances: Mapping[str, str]  # loft_id -> meters as the exact text of the JSON number


@dataclass(frozen=True)
class EntryResult:
    ring: str
    loft_id: str
    status: str  # finished | no_arrival | no_distance | clock_unknown | only_before_release
    arrival_ring: str | None = None
    timer_id: str | None = None
    seq: int | None = None
    arrived_at: int | None = None
    clock_basis: str | None = None
    flight_us: int | None = None
    speed: Fraction | None = None  # meters per minute, exact
    doubtful: bool = False


@dataclass(frozen=True)
class Anomaly:
    kind: str  # duplicate_entry_ring | inconsistent_clock_checks
    ring: str | None = None
    timer_id: str | None = None
    segment_start_seq: int | None = None  # seq of the power_on that began the segment; None: first


@dataclass(frozen=True)
class RaceOutcome:
    race_id: str
    release_at: int
    entries: tuple[EntryResult, ...]
    anomalies: tuple[Anomaly, ...]


@dataclass(frozen=True)
class RaceContext:
    """What `compute_race` needs for one race: the three arguments, packed by the storage."""

    race: Race
    timer_events: tuple[TimerEvent, ...]
    replacements: tuple[RingReplacement, ...]


@dataclass(frozen=True)
class Normalized:
    """An accepted event: its normalized form, the raw body text and the warnings (R-10)."""

    event: Race | TimerEvent | RingReplacement
    raw: str
    warnings: tuple[str, ...] = ()

    def key(self) -> tuple[str | int, ...]:
        """The unique key of the event: (race_id,), (timer_id, seq) or (old_ring, new_ring)."""
        match self.event:
            case Race():
                return (self.event.race_id,)
            case TimerEvent():
                return (self.event.timer_id, self.event.seq)
            case RingReplacement():
                return (self.event.old_ring, self.event.new_ring)


@dataclass(frozen=True)
class Invalid:
    """A body that cannot be accepted; `reason` is the code of the 400 response (R-9)."""

    reason: str


def content_of(event: Race | TimerEvent | RingReplacement) -> tuple[object, ...]:
    """The content of an event as plan R-11 defines it: what a repeat must equal.

    The key of the event is not in it. The metres compare by value and the order of the
    entries counts; the order of the keys of `distances` does not.
    """
    match event:
        case Race():
            return (
                event.release_at,
                tuple((e.ring, e.loft_id) for e in event.entries),
                tuple(sorted((loft, number_key(m)) for loft, m in event.distances.items())),
            )
        case TimerEvent():
            return (event.type, event.clock, event.true_time, event.race_id, event.ring)
        case RingReplacement():
            return ()  # the key is the whole content: a conflict cannot happen


@dataclass(frozen=True)
class SeasonContext:
    """Everything of the club: what `season_reliability` and the race list need."""

    races: tuple[Race, ...]
    timer_events: tuple[TimerEvent, ...]
    replacements: tuple[RingReplacement, ...]


@dataclass(frozen=True)
class BirdStart:
    """One start of a bird: the race, the ring of the entry and what `compute_race` said."""

    race_id: str
    release_at: int
    ring: str
    status: str  # a status of EntryResult
    doubtful: bool


@dataclass(frozen=True)
class BirdRow:
    rings: tuple[str, ...]  # every ring of the class, ascending
    starts: int
    finished: int
    not_recorded: int  # no_arrival, only_before_release
    unconfirmed: int  # clock_unknown, no_distance: not counted as lost (analysis 7.1)
    always_lost: bool
    races: tuple[BirdStart, ...]
