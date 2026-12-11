"""content_of: the content of an event for the comparison of repeats (plan R-11)."""

from pigeon.core.model import Entry, Race, RingReplacement, TimerEvent, content_of

ENTRIES = (Entry("X-1", "LA"), Entry("X-2", "LB"))


def race(
    entries: tuple[Entry, ...] = ENTRIES,
    distances: dict[str, str] | None = None,
    release_at: int = 5,
) -> Race:
    return Race("R", release_at, entries, distances or {"LA": "100000", "LB": "5.5"})


def test_race_distances_compare_by_value_and_not_by_order() -> None:
    same = race(distances={"LB": "5.50", "LA": "1e5"})
    assert content_of(same) == content_of(race())


def test_race_difference_in_any_part_is_a_difference() -> None:
    base = content_of(race())
    assert content_of(race(release_at=6)) != base
    assert content_of(race(entries=tuple(reversed(ENTRIES)))) != base  # the order of entries counts
    assert content_of(race(entries=ENTRIES[:1])) != base
    assert content_of(race(distances={"LA": "100000.0000001", "LB": "5.5"})) != base
    assert content_of(race(distances={"LA": "100000"})) != base
    assert content_of(race(distances={"LA": "100000", "LB": "5.5", "LC": "1"})) != base
    assert content_of(race(distances={"LA": "100000", "LC": "5.5"})) != base


def arrival(**changes: object) -> TimerEvent:
    fields: dict[str, object] = {
        "timer_id": "T1", "seq": 1, "type": "arrival", "clock": 10, "race_id": "R1", "ring": "A",
    }  # fmt: skip
    return TimerEvent(**{**fields, **changes})  # type: ignore[arg-type]


def test_timer_event_content_is_type_and_the_four_fields() -> None:
    base = content_of(arrival())
    assert content_of(arrival()) == base
    for change in ({"clock": 11}, {"race_id": "R2"}, {"race_id": None}, {"ring": None},
                   {"type": "power_on"}, {"true_time": 10}):  # fmt: skip
        assert content_of(arrival(**change)) != base, change


def test_a_missing_field_equals_a_missing_field() -> None:
    assert content_of(arrival(ring=None)) == content_of(arrival(ring=None))


def test_kinds_of_events_do_not_collide() -> None:
    assert content_of(RingReplacement("A", "B")) != content_of(arrival())
    assert content_of(RingReplacement("A", "B")) == content_of(RingReplacement("A", "B"))
