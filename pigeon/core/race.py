"""Result of one race (plan, step 4, rules 1 ... 11). Pure; the single source for every output."""

from collections import defaultdict
from collections.abc import Iterable
from fractions import Fraction

from pigeon.core.clock import segment_checks, true_time
from pigeon.core.model import (
    Anomaly,
    EntryResult,
    Known,
    Race,
    RaceOutcome,
    RingReplacement,
    TimerEvent,
    Unknown,
)
from pigeon.core.numbers import meters_value
from pigeon.core.rings import RingIndex

_US_PER_MINUTE = 60_000_000


def compute_race(
    race: Race, timer_events: Iterable[TimerEvent], replacements: Iterable[RingReplacement]
) -> RaceOutcome:
    events = list(timer_events)
    ring_index = RingIndex(replacements)  # one graph of replacements per call (V4-4)
    clock_events: defaultdict[str, list[TimerEvent]] = defaultdict(list)
    for e in events:
        if e.type in ("power_on", "clock_check"):
            clock_events[e.timer_id].append(e)

    # Rule 1: the first entry of a ring counts; later ones are dropped and reported.
    entries = []
    seen_rings: set[str] = set()
    anomalies = []
    for entry in race.entries:
        if entry.ring in seen_rings:
            anomalies.append(Anomaly("duplicate_entry_ring", ring=entry.ring))
        else:
            seen_rings.add(entry.ring)
            entries.append(entry)

    # Rule 2. An arrival without `clock` cannot exist in the database; it would give no moment.
    arrivals = [
        e
        for e in events
        if e.type == "arrival" and e.race_id == race.race_id and e.ring and e.clock is not None
    ]

    # Arrivals of this race by ring, once per call (V4-5); the index keeps the order of `arrivals`.
    by_ring: defaultdict[str, list[tuple[int, TimerEvent]]] = defaultdict(list)
    for index, a in enumerate(arrivals):
        assert a.ring is not None  # filtered above
        by_ring[a.ring].append((index, a))

    results = []
    distances: dict[str, Fraction | None] = {}  # one conversion per loft, not per entry (R-8)
    for entry in entries:
        if entry.loft_id not in distances:
            distances[entry.loft_id] = meters_value(race.distances.get(entry.loft_id, ""))
        meters = distances[entry.loft_id]  # rule 3
        if meters is None:
            results.append(EntryResult(entry.ring, entry.loft_id, "no_distance"))
            continue
        ring_class = ring_index.class_of(entry.ring)
        # Rule 4: same ring, or a ring that is no entry of this race but is in the same class.
        found = list(by_ring.get(entry.ring, ()))
        for other in ring_class:
            if other != entry.ring and other not in seen_rings:
                found.extend(by_ring.get(other, ()))
        candidates = [a for _, a in sorted(found, key=lambda item: item[0])]  # arrivals order
        if not candidates:
            results.append(EntryResult(entry.ring, entry.loft_id, "no_arrival"))
            continue
        known: list[tuple[TimerEvent, Known]] = []
        unknown: list[TimerEvent] = []
        for a in candidates:
            assert a.clock is not None  # filtered above
            t = true_time(clock_events[a.timer_id], a.seq, a.clock)
            if isinstance(t, Unknown):
                unknown.append(a)
            elif t.moment > race.release_at:  # rule 7: strictly after the release (A-9)
                known.append((a, t))
        if not known:
            status = "clock_unknown" if unknown else "only_before_release"
            results.append(EntryResult(entry.ring, entry.loft_id, status))
            continue
        # Ties on the moment: smaller timer_id (str order is UTF-8 byte order, R-7), then seq.
        chosen, t = min(known, key=lambda k: (k[1].moment, k[0].timer_id, k[0].seq))
        flight = t.moment - race.release_at
        doubtful = any(not (u.timer_id == chosen.timer_id and u.seq > chosen.seq) for u in unknown)
        results.append(
            EntryResult(
                entry.ring,
                entry.loft_id,
                "finished",
                arrival_ring=chosen.ring,
                timer_id=chosen.timer_id,
                seq=chosen.seq,
                arrived_at=t.moment,
                clock_basis=t.basis,
                flight_us=flight,
                speed=meters * _US_PER_MINUTE / flight,  # flight > 0: no division by zero
                doubtful=doubtful,
            )
        )

    # Rule 11: one anomaly per segment with an arrival of this race and checks of unequal offsets.
    segments: set[tuple[str, int | None]] = set()
    for a in arrivals:
        lower, checks = segment_checks(clock_events[a.timer_id], a.seq)
        offsets = {
            c.true_time - c.clock
            for c in checks
            if c.true_time is not None and c.clock is not None
        }
        if len(offsets) >= 2:
            segments.add((a.timer_id, lower))
    for timer_id, start in sorted(segments, key=lambda s: (s[0], s[1] is not None, s[1] or 0)):
        anomalies.append(Anomaly("inconsistent_clock_checks", None, timer_id, start))

    return RaceOutcome(race.race_id, race.release_at, tuple(results), tuple(anomalies))

