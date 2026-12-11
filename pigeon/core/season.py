"""Reliability of the birds over the season (plan, step 13, `season_reliability`).

Every result comes from `compute_race`: there is no second implementation of the calculation.
"""

from collections.abc import Iterable
from fractions import Fraction

from pigeon.core.model import BirdRow, BirdStart, Race, RingReplacement, TimerEvent
from pigeon.core.race import compute_race
from pigeon.core.rings import RingIndex

_NOT_RECORDED = ("no_arrival", "only_before_release")
_UNCONFIRMED = ("clock_unknown", "no_distance")
ALWAYS_LOST_MIN_STARTS = 2  # analysis 7.1: one start is too little to say "always"


def season_reliability(
    races: Iterable[Race],
    timer_events: Iterable[TimerEvent],
    replacements: Iterable[RingReplacement],
) -> list[BirdRow]:
    """One row per bird (a ring class with at least one entry), the most reliable first."""
    race_list = list(races)
    event_list = list(timer_events)
    replacement_list = list(replacements)

    ring_index = RingIndex(replacement_list)  # one graph for the whole call (V4-4)
    classes: dict[str, frozenset[str]] = {}  # entry ring -> its class
    for race in race_list:
        for entry in race.entries:
            if entry.ring not in classes:
                classes[entry.ring] = ring_index.class_of(entry.ring)

    starts_by_class: dict[frozenset[str], list[BirdStart]] = {c: [] for c in classes.values()}
    for race in race_list:
        outcome = compute_race(race, event_list, replacement_list)
        started: set[frozenset[str]] = set()
        for result in outcome.entries:  # entry order: the first entry of a class is its start
            ring_class = classes[result.ring]
            if ring_class in started:
                continue
            started.add(ring_class)
            start = BirdStart(
                race.race_id, race.release_at, result.ring, result.status, result.doubtful
            )
            starts_by_class[ring_class].append(start)

    rows = []
    for ring_class, starts in starts_by_class.items():
        starts.sort(key=lambda s: (s.release_at, s.race_id))
        finished = sum(s.status == "finished" for s in starts)
        not_recorded = sum(s.status in _NOT_RECORDED for s in starts)
        unconfirmed = sum(s.status in _UNCONFIRMED for s in starts)
        rows.append(
            BirdRow(
                rings=tuple(sorted(ring_class)),
                starts=len(starts),
                finished=finished,
                not_recorded=not_recorded,
                unconfirmed=unconfirmed,
                always_lost=len(starts) >= ALWAYS_LOST_MIN_STARTS and not_recorded == len(starts),
                races=tuple(starts),
            )
        )
    # share finished/starts, exact (Fraction compares cross-wise), then more starts, then ring
    rows.sort(key=lambda r: (-Fraction(r.finished, r.starts), -r.starts, r.rings[0]))
    return rows
