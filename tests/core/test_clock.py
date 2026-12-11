"""Step 2: true_time (T2.1 ... T2.19). Day26/day00 follow the plan's notation."""

import random

import pytest

from pigeon.core.clock import true_time
from pigeon.core.model import Known, TimerEvent, Unknown
from tests.support import clock_check, day00, day26, power_on, us

# Event sets shared by several tests (plan, step 2).
SET_P3 = [power_on(10), clock_check(12, day00("01:00:00"), day26("07:50:00"))]
SET_P5 = [power_on(1), power_on(3), clock_check(4, day00("00:10:00"), day26("08:00:00"))]
SET_TWO_CHECKS = [
    power_on(1),
    clock_check(3, day00("00:10:00"), day26("07:00:00")),
    clock_check(6, day00("00:40:00"), day26("07:30:10")),
]

# (events, seq, clock, expected) -- cases that also serve the order-independence test T2.18.
ORDER_CASES: list[tuple[list[TimerEvent], int, int, Known | Unknown]] = [
    (SET_P3, 11, day00("00:40:00"), Known(day26("07:30:00"), "check_after", 12)),  # T2.2
    (SET_P3, 13, day00("01:10:00"), Known(day26("08:00:00"), "check_before", 12)),  # T2.3
    (
        [power_on(1), clock_check(2, us("2030-01-01T00:05:00Z"), day26("05:00:00"))],
        3,
        us("2030-01-01T03:05:00Z"),
        Known(day26("08:00:00"), "check_before", 2),  # T2.4
    ),
    (SET_P5, 2, day00("00:30:00"), Unknown("no_check_in_segment")),  # T2.5
    (SET_P5, 5, day00("00:15:00"), Known(day26("08:05:00"), "check_before", 4)),  # T2.6
    (SET_TWO_CHECKS, 2, day00("00:05:00"), Known(day26("06:55:00"), "check_after", 3)),  # T2.12
    (SET_TWO_CHECKS, 4, day00("00:20:00"), Known(day26("07:10:10"), "check_after", 6)),  # T2.13
    (SET_TWO_CHECKS, 7, day00("00:50:00"), Known(day26("07:40:10"), "check_before", 6)),  # T2.14
]


def test_t2_1_no_clock_events_first_segment() -> None:
    result = true_time([], 1, day26("07:12:30"))
    assert result == Known(day26("07:12:30"), "first_segment", None)
    assert result == Known(us("2026-06-01T07:12:30Z"), "first_segment")


def test_t2_2_check_after_arrival() -> None:
    result = true_time(SET_P3, 11, day00("00:40:00"))
    assert result == Known(day26("07:30:00"), "check_after", 12)
    assert isinstance(result, Known)
    assert result.moment - day00("00:40:00") == 833_611_800 * 1_000_000  # the offset, in us


def test_t2_3_check_before_arrival() -> None:
    result = true_time(SET_P3, 13, day00("01:10:00"))
    assert result == Known(day26("08:00:00"), "check_before", 12)


def test_t2_4_offset_into_the_past() -> None:
    events = [power_on(1), clock_check(2, us("2030-01-01T00:05:00Z"), day26("05:00:00"))]
    result = true_time(events, 3, us("2030-01-01T03:05:00Z"))
    assert result == Known(day26("08:00:00"), "check_before", 2)
    assert isinstance(result, Known)
    assert result.moment - us("2030-01-01T03:05:00Z") == -113_166_300 * 1_000_000


def test_t2_5_segment_without_check_is_unknown() -> None:
    assert true_time(SET_P5, 2, day00("00:30:00")) == Unknown("no_check_in_segment")


def test_t2_6_next_segment_uses_its_own_check() -> None:
    assert true_time(SET_P5, 5, day00("00:15:00")) == Known(day26("08:05:00"), "check_before", 4)


def test_t2_7_p10_state_1() -> None:
    assert true_time([], 2, day00("00:20:00")) == Known(
        us("2000-01-01T00:20:00Z"), "first_segment"
    )


def test_t2_8_p10_state_2() -> None:
    assert true_time([power_on(1)], 2, day00("00:20:00")) == Unknown("no_check_in_segment")


def test_t2_9_p10_state_3_check_without_power_on() -> None:
    events = [clock_check(4, day00("01:00:00"), day26("08:10:00"))]
    assert true_time(events, 2, day00("00:20:00")) == Known(day26("07:30:00"), "check_after", 4)


def test_t2_10_p10_state_4() -> None:
    events = [power_on(1), clock_check(4, day00("01:00:00"), day26("08:10:00"))]
    assert true_time(events, 2, day00("00:20:00")) == Known(day26("07:30:00"), "check_after", 4)


def test_t2_11_p10_state_5() -> None:
    events = [power_on(1), power_on(3), clock_check(4, day00("01:00:00"), day26("08:10:00"))]
    assert true_time(events, 2, day00("00:20:00")) == Unknown("no_check_in_segment")


def test_t2_12_two_checks_arrival_before_both() -> None:
    result = true_time(SET_TWO_CHECKS, 2, day00("00:05:00"))
    assert result == Known(day26("06:55:00"), "check_after", 3)


def test_t2_13_nearest_after_not_nearest_overall() -> None:
    # Check seq 3 is closer in seq to the arrival (4), but the rule takes the nearest AFTER: seq 6.
    result = true_time(SET_TWO_CHECKS, 4, day00("00:20:00"))
    assert result == Known(day26("07:10:10"), "check_after", 6)


def test_t2_14_arrival_after_both_checks_uses_the_later() -> None:
    result = true_time(SET_TWO_CHECKS, 7, day00("00:50:00"))
    assert result == Known(day26("07:40:10"), "check_before", 6)
    # offsets of the two checks differ: 833 611 800 s and 833 611 810 s
    first, second = SET_TWO_CHECKS[1], SET_TWO_CHECKS[2]
    assert first.true_time is not None and first.clock is not None
    assert second.true_time is not None and second.clock is not None
    assert first.true_time - first.clock == 833_611_800 * 1_000_000
    assert second.true_time - second.clock == 833_611_810 * 1_000_000


def test_t2_15_offset_is_not_carried_over_a_power_on() -> None:
    events = [power_on(1), clock_check(2, day00("00:10:00"), day26("07:00:00")), power_on(3)]
    assert true_time(events, 4, day00("00:05:00")) == Unknown("no_check_in_segment")


def test_t2_16_clock_around_the_epoch() -> None:
    events = [power_on(1), clock_check(3, us("1970-01-01T01:00:00Z"), day26("07:50:00"))]
    result = true_time(events, 2, us("1970-01-01T00:40:00Z"))
    assert result == Known(day26("07:30:00"), "check_after", 3)


def test_t2_17_result_out_of_range() -> None:
    events = [
        power_on(1),
        clock_check(3, day00("00:00:00"), day26("00:00:00")),
    ]
    result = true_time(events, 2, us("9999-12-31T00:00:00Z"))
    assert result == Unknown("time_out_of_range")


def test_t2_17_range_edges() -> None:
    # exactly 9999-12-31T23:59:59.999999Z is inside, one microsecond later is not
    events = [power_on(1), clock_check(3, 0, 1_000_000)]
    inside = true_time(events, 2, 253_402_300_799_999_999 - 1_000_000)
    assert inside == Known(253_402_300_799_999_999, "check_after", 3)
    assert true_time(events, 2, 253_402_300_799_999_999 - 999_999) == Unknown("time_out_of_range")
    low = [power_on(1), clock_check(3, 1_000_000, 0)]
    assert true_time(low, 2, -62_135_596_800_000_000 + 1_000_000) == Known(
        -62_135_596_800_000_000, "check_after", 3
    )
    assert true_time(low, 2, -62_135_596_800_000_000 + 999_999) == Unknown("time_out_of_range")


def test_t2_18_order_of_events_does_not_matter() -> None:
    rng = random.Random(20260611)
    for events, seq, clock, expected in ORDER_CASES:
        for _ in range(20):
            shuffled = list(events)
            rng.shuffle(shuffled)
            assert true_time(shuffled, seq, clock) == expected


def test_t2_19_one_check_with_zero_offset_second_check() -> None:
    events = [
        power_on(1),
        clock_check(3, day00("01:00:00"), day26("07:50:00")),
        clock_check(5, day26("08:30:00"), day26("08:30:00")),
    ]
    assert true_time(events, 2, day00("00:40:00")) == Known(day26("07:30:00"), "check_after", 3)
    assert true_time(events, 4, day26("08:00:00")) == Known(day26("08:00:00"), "check_after", 5)
    assert true_time(events, 6, day26("08:40:00")) == Known(day26("08:40:00"), "check_before", 5)


@pytest.mark.parametrize("event_seq", [2, 3])
def test_event_with_the_same_seq_is_neither_before_nor_after(event_seq: int) -> None:
    # Not in the database (unique key), but the function must not raise (plan, step 2, item 5).
    events = [
        power_on(event_seq),
        clock_check(event_seq, day00("00:10:00"), day26("07:00:00")),
    ]
    result = true_time(events, event_seq, day00("00:20:00"))
    assert result == Known(day00("00:20:00"), "first_segment")


def test_other_event_types_and_unfinished_checks_are_ignored() -> None:
    events = [
        TimerEvent("T1", 1, "arrival", clock=day00("00:01:00"), race_id="R", ring="A"),
        TimerEvent("T1", 3, "clock_check"),  # no clock / true_time: cannot give an offset
    ]
    assert true_time(events, 2, day00("00:20:00")) == Known(day00("00:20:00"), "first_segment")
