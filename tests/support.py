"""Helpers shared by tests: moments as integer microseconds, event builders."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pigeon.core.model import Entry, Invalid, Race, RingReplacement, TimerEvent
from pigeon.ingest import normalize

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


FA_PATH = Path(__file__).parent / "fixtures" / "fa.jsonl"


def load_fa() -> tuple[dict[str, Race], list[TimerEvent], list[RingReplacement]]:
    """Fixture F-A (plan, appendix A) as core types: races by id, timer events, replacements.

    Stands in for `normalize` (step 6) in the core tests. Metres stay text (the exact JSON token).
    """
    races: dict[str, Race] = {}
    timer_events: list[TimerEvent] = []
    replacements: list[RingReplacement] = []
    for line in FA_PATH.read_text().splitlines():
        e = json.loads(line, parse_int=str, parse_float=str)
        if e["type"] == "race":
            races[e["race_id"]] = Race(
                e["race_id"],
                us(e["release_at"]),
                tuple(Entry(x["ring"], x["loft_id"]) for x in e["entries"]),
                dict(e["distances_m"]),
            )
        elif e["type"] == "ring_replaced":
            replacements.append(RingReplacement(e["old_ring"], e["new_ring"]))
        else:
            timer_events.append(
                TimerEvent(
                    timer_id=e["timer_id"],
                    seq=int(e["seq"]),
                    type=e["type"],
                    clock=us(e["clock"]) if "clock" in e else None,
                    true_time=us(e["true_time"]) if "true_time" in e else None,
                    race_id=e.get("race_id"),
                    ring=e.get("ring"),
                )
            )
    return races, timer_events, replacements


def make_race(
    entries: list[tuple[str, str]], distances: dict[str, str], race_id: str = "R"
) -> Race:
    """A race released at 06:00:00 on 2026-06-01 (the F-A release time)."""
    return Race(race_id, day26("06:00:00"), tuple(Entry(r, ln) for r, ln in entries), distances)


def arrival(
    timer_id: str, seq: int, ring: str | None, clock: int, race_id: str | None = "R"
) -> TimerEvent:
    return TimerEvent(
        timer_id=timer_id, seq=seq, type="arrival", clock=clock, race_id=race_id, ring=ring
    )


def core_events(
    events: list[dict[str, Any]],
) -> tuple[list[Race], list[TimerEvent], list[RingReplacement]]:
    """Events of the protocol (dicts) -> core types, by the `normalize` of the application."""
    races: list[Race] = []
    timer_events: list[TimerEvent] = []
    replacements: list[RingReplacement] = []
    for e in events:
        normalized = normalize(json.dumps(e).encode())
        assert not isinstance(normalized, Invalid), (e, normalized)
        match normalized.event:
            case Race() as race:
                races.append(race)
            case TimerEvent() as timer:
                timer_events.append(timer)
            case RingReplacement() as replacement:
                replacements.append(replacement)
    return races, timer_events, replacements


# Plan, step 13, T13.1: the eight birds of season F-S, in the order of the answer.
# (rings, starts, finished, not_recorded, unconfirmed, always_lost, [(race, status)])
SIM = "SIM-UA-26-"
FINISHED_4 = [(f"SIM-R{n}", "finished") for n in (1, 2, 3, 4)]
SEASON_BIRDS: list[tuple[list[str], int, int, int, int, bool, list[tuple[str, str]]]] = [
    ([SIM + "0001"], 4, 4, 0, 0, False, FINISHED_4),
    ([SIM + "0003", SIM + "0103"], 4, 4, 0, 0, False, FINISHED_4),
    ([SIM + "0004", SIM + "0104"], 4, 4, 0, 0, False, FINISHED_4),
    ([SIM + "0007"], 4, 4, 0, 0, False, FINISHED_4),
    ([SIM + "0105"], 2, 2, 0, 0, False, [("SIM-R3", "finished"), ("SIM-R4", "finished")]),
    (
        [SIM + "0006"],
        4,
        3,
        0,
        1,
        False,
        [
            ("SIM-R1", "finished"),
            ("SIM-R2", "clock_unknown"),
            ("SIM-R3", "finished"),
            ("SIM-R4", "finished"),
        ],
    ),
    ([SIM + "0005"], 2, 1, 1, 0, False, [("SIM-R1", "finished"), ("SIM-R2", "no_arrival")]),
    (
        [SIM + "0002"],
        4,
        0,
        4,
        0,
        True,
        [
            ("SIM-R1", "only_before_release"),
            ("SIM-R2", "no_arrival"),
            ("SIM-R3", "no_arrival"),
            ("SIM-R4", "no_arrival"),
        ],
    ),
]
