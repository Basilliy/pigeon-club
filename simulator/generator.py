"""Season file -> events of the protocol, and the order of one cycle (plan, step 11).

The generator goes from the true time to the `clock` a timer would show; the application goes the
other way. The simulator knows only the HTTP protocol and never imports `pigeon` (M-3).
"""

import random
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

Event = dict[str, Any]
Planned = tuple[Event, bool]  # (event, belongs to the late group)

REPEAT_PROBABILITY = 0.2  # F-3: the same event may arrive again


class SeasonError(ValueError):
    """The season file cannot be turned into events; the message starts with a stable code."""


def _parse(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


def _format(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _timer_events(timer: dict[str, Any]) -> list[Event]:
    """Events of one timer; the clock after a power_on is `reset_to + (true - power_on moment)`.

    A `clock_check` does not change the clock (A-1). Before the first power_on clock == true time.
    """
    timer_id = timer["timer_id"]
    events: list[Event] = []
    previous: datetime | None = None
    reset: tuple[datetime, datetime] | None = None  # (true moment of power_on, value it reset to)
    for seq, item in enumerate(timer["timeline"], start=1):
        true = _parse(item["true"])
        if previous is not None and true < previous:
            raise SeasonError(f"timeline_not_sorted: timer {timer_id}, element {seq}")
        previous = true
        kind = item["kind"]
        if kind == "power_on":
            reset = (true, _parse(item["reset_to"]))
        clock = true if reset is None else reset[1] + (true - reset[0])
        event: Event = {"type": kind, "timer_id": timer_id, "seq": seq, "clock": _format(clock)}
        if kind == "arrival":
            event["race_id"] = item["race_id"]
            event["ring"] = item["ring"]
        elif kind == "clock_check":
            event["true_time"] = _format(true)
        elif kind != "power_on":
            raise SeasonError(f"unknown_kind: timer {timer_id}, element {seq}, kind {kind!r}")
        events.append(event)
    return events


def generate(season: dict[str, Any]) -> list[Planned]:
    """All events of the season, each with a flag: does it belong to the late group.

    The late group is every event of a silent timer and every late `ring_replaced`.
    """
    try:
        events: list[Planned] = [({"type": "race", **race}, False) for race in season["races"]]
        for timer in season["timers"]:
            silent = bool(timer["silent"])
            events += [(e, silent) for e in _timer_events(timer)]
        for pair in season["ring_replacements"]:
            event: Event = {
                "type": "ring_replaced",
                "old_ring": pair["old_ring"],
                "new_ring": pair["new_ring"],
            }
            events.append((event, bool(pair["late"])))
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        if isinstance(exc, SeasonError):
            raise
        raise SeasonError(f"malformed_season: {type(exc).__name__}: {exc}") from exc
    return events


def cycle_plan(events: Sequence[Planned], seed: int) -> list[Event]:
    """The order of one cycle: the main group shuffled, then the late group shuffled.

    After each event the same event follows again with probability 0.2. The same seed gives the
    same plan; the cycle n uses the seed SIM_SEED + n.
    """
    rng = random.Random(seed)
    main = [e for e, late in events if not late]
    late = [e for e, late in events if late]
    rng.shuffle(main)
    rng.shuffle(late)
    plan: list[Event] = []
    for event in main + late:
        plan.append(event)
        if rng.random() < REPEAT_PROBABILITY:
            plan.append(event)
    return plan
