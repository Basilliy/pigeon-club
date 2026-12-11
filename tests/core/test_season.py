"""Step 13: `season_reliability` (T13.1 ... T13.3 and what they rely on). Core only: no database."""

import json
import time
from pathlib import Path
from typing import Any

import pytest

from pigeon.core.model import BirdRow, Entry, Race, RingReplacement, TimerEvent
from pigeon.core.season import season_reliability
from simulator.generator import generate
from tests.support import SEASON_BIRDS, arrival, core_events, day00, day26, power_on, us

pytestmark = pytest.mark.timeout(5)

SEASON = json.loads((Path(__file__).parents[2] / "simulator/season.json").read_text())


def season_events() -> list[dict[str, Any]]:
    return [event for event, _late in generate(SEASON)]


def summary(rows: list[BirdRow]) -> list[tuple[Any, ...]]:
    return [
        (
            list(r.rings),
            r.starts,
            r.finished,
            r.not_recorded,
            r.unconfirmed,
            r.always_lost,
            [(s.race_id, s.status) for s in r.races],
        )
        for r in rows
    ]


def test_t13_1_the_season_of_the_simulator() -> None:
    races, timer_events, replacements = core_events(season_events())
    rows = season_reliability(races, timer_events, replacements)
    assert summary(rows) == [tuple(b) for b in SEASON_BIRDS]
    # the only doubtful result: 0007 in SIM-R2 (a segment without a check after the arrival)
    doubtful = [(r.rings[0], s.race_id) for r in rows for s in r.races if s.doubtful]
    assert doubtful == [("SIM-UA-26-0007", "SIM-R2")]


def test_t13_1_races_of_a_bird_are_in_release_order_with_the_ring_of_the_entry() -> None:
    races, timer_events, replacements = core_events(season_events())
    rows = season_reliability(races, timer_events, replacements)
    by_ring = {r.rings[0]: r for r in rows}
    row = by_ring["SIM-UA-26-0003"]
    assert [(s.race_id, s.ring) for s in row.races] == [
        ("SIM-R1", "SIM-UA-26-0003"),
        ("SIM-R2", "SIM-UA-26-0003"),
        ("SIM-R3", "SIM-UA-26-0103"),
        ("SIM-R4", "SIM-UA-26-0103"),
    ]
    assert [s.release_at for s in row.races] == sorted(s.release_at for s in row.races)


def test_t13_2_a_late_replacement_merges_two_birds() -> None:
    events = season_events()
    without = [
        e
        for e in events
        if not (e["type"] == "ring_replaced" and e["old_ring"] == "SIM-UA-26-0004")
    ]
    races, timer_events, replacements = core_events(without)
    rows = season_reliability(races, timer_events, replacements)
    got = [(list(r.rings), r.finished, r.starts) for r in rows]
    assert got == [
        (["SIM-UA-26-0001"], 4, 4),
        (["SIM-UA-26-0003", "SIM-UA-26-0103"], 4, 4),
        (["SIM-UA-26-0007"], 4, 4),
        (["SIM-UA-26-0105"], 2, 2),
        (["SIM-UA-26-0104"], 1, 1),
        (["SIM-UA-26-0006"], 3, 4),
        (["SIM-UA-26-0004"], 2, 3),
        (["SIM-UA-26-0005"], 1, 2),
        (["SIM-UA-26-0002"], 0, 4),
    ]
    assert [r.starts for r in rows if r.rings == ("SIM-UA-26-0004",)] == [3]
    four = [r for r in rows if r.rings == ("SIM-UA-26-0004",)][0]
    assert [(s.race_id, s.status) for s in four.races][-1] == ("SIM-R3", "no_arrival")
    # with the event the table of T13.1 comes back
    races, timer_events, replacements = core_events(events)
    assert len(season_reliability(races, timer_events, replacements)) == 8


def thresholds() -> tuple[list[Race], list[TimerEvent], list[RingReplacement]]:
    q1 = Race(
        "Q1",
        day26("06:00:00"),
        tuple(
            Entry(ring, loft)
            for ring, loft in [
                ("B-1", "LA"),
                ("B-2", "LA"),
                ("B-3", "LA"),
                ("B-4", "LX"),
                ("B-5", "LA"),
                ("B-6", "LA"),
            ]
        ),
        {"LA": "100000"},
    )
    q2 = Race(
        "Q2",
        us("2026-06-08T06:00:00Z"),
        tuple(
            Entry(ring, loft)
            for ring, loft in [("B-1", "LA"), ("B-2", "LA"), ("B-4", "LX"), ("B-5", "LA")]
        ),
        {"LA": "100000"},
    )
    timer_events = [
        power_on(1, "TQ"),
        arrival("TQ", 2, "B-1", day00("08:00:00"), "Q1"),
        arrival("TQ", 3, "B-1", day00("08:30:00"), "Q2"),
        arrival("TP", 1, "B-5", day26("07:20:00"), "Q1"),
        arrival("TP", 2, "B-6", day26("07:20:00"), "Q1"),
    ]
    return [q1, q2], timer_events, [RingReplacement("B-5", "B-6")]


def test_t13_3_thresholds() -> None:
    rows = season_reliability(*thresholds())
    assert [
        (list(r.rings), r.starts, r.finished, r.not_recorded, r.unconfirmed, r.always_lost)
        for r in rows
    ] == [
        (["B-5", "B-6"], 2, 1, 1, 0, False),
        (["B-1"], 2, 0, 0, 2, False),
        (["B-2"], 2, 0, 2, 0, True),
        (["B-4"], 2, 0, 0, 2, False),
        (["B-3"], 1, 0, 1, 0, False),
    ]
    # two entries of one class in one race: one start, by the first entry
    both = rows[0]
    assert [(s.race_id, s.ring, s.status) for s in both.races] == [
        ("Q1", "B-5", "finished"),
        ("Q2", "B-5", "no_arrival"),
    ]


def test_a_ring_that_is_no_entry_makes_no_bird() -> None:
    races, timer_events, _ = thresholds()
    rows = season_reliability(races, timer_events, [RingReplacement("B-9", "B-10")])
    assert all("B-9" not in r.rings and "B-10" not in r.rings for r in rows)


def test_equal_fractions_are_ordered_by_starts_then_by_ring() -> None:
    def bird(prefix: str, finished: int, starts: int) -> tuple[list[Race], list[TimerEvent]]:
        races = []
        events = []
        for n in range(starts):
            race_id = f"{prefix}{n}"
            ring = f"{prefix}-R"
            races.append(Race(race_id, day26("06:00:00"), (Entry(ring, "L"),), {"L": "60000"}))
            if n < finished:
                events.append(arrival(f"T{prefix}", n + 1, ring, day26("07:00:00"), race_id))
        return races, events

    all_races: list[Race] = []
    all_events: list[TimerEvent] = []
    # 1/3 = 2/6; 1/2 is above both; the equal pair differs by starts (6 before 3), "z" and "y"
    # have the same fraction and the same starts, so the ring decides
    cases = [("a", 1, 3), ("b", 2, 6), ("c", 1, 2), ("z", 1, 3), ("y", 1, 3)]
    for prefix, finished, starts in cases:
        r, e = bird(prefix, finished, starts)
        all_races += r
        all_events += e
    rows = season_reliability(all_races, all_events, [])
    assert [(r.rings[0], r.finished, r.starts) for r in rows] == [
        ("c-R", 1, 2),
        ("b-R", 2, 6),
        ("a-R", 1, 3),
        ("y-R", 1, 3),
        ("z-R", 1, 3),
    ]


def test_t13_12_season_classes_are_built_once() -> None:
    races = [
        Race(
            f"R{n:03d}",
            day26("06:00:00"),
            tuple(Entry(f"r{n}-{i}", "LA") for i in range(100)),
            {"LA": "100000"},
        )
        for n in range(100)
    ]
    replacements = [RingReplacement(f"x{i}", f"y{i}") for i in range(2000)]
    start = time.perf_counter()
    rows = season_reliability(races, [], replacements)
    assert time.perf_counter() - start < 3
    assert len(rows) == 10_000
