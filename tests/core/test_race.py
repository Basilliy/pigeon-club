"""Step 4: compute_race (T4.1 ... T4.21 and extras). Speeds are compared as exact fractions."""

import random
import time
from fractions import Fraction

import pytest

from pigeon.core.model import Anomaly, EntryResult, RaceOutcome, RingReplacement, TimerEvent
from pigeon.core.numbers import meters_value
from pigeon.core.race import compute_race
from tests.support import (
    arrival,
    clock_check,
    day00,
    day26,
    load_fa,
    make_race,
    power_on,
    us,
)

LA = {"LA": "100000"}
T0720 = day26("07:20:00")  # 4800 s after the release; 100000 m -> 1250 m/min


def one_bird(events: list[TimerEvent], meters: str = "100000") -> EntryResult:
    """Result of the single entry X-1 (loft LA) for the given events."""
    race = make_race([("X-1", "LA")], {"LA": meters})
    outcome = compute_race(race, events, [])
    assert len(outcome.entries) == 1
    return outcome.entries[0]


def statuses(outcome: RaceOutcome) -> dict[str, str]:
    return {e.ring: e.status for e in outcome.entries}


def test_t4_1_first_arrival_of_f_a() -> None:
    races, events, replacements = load_fa()
    first = [e for e in events if e.timer_id == "T1" and e.seq == 1]
    outcome = compute_race(races["R1"], first, replacements)
    result = outcome.entries[0]
    assert result.ring == "UA-26-0001"
    assert result.status == "finished"
    assert result.flight_us == 4350 * 1_000_000
    assert result.speed == Fraction(40000, 29)
    assert result.speed * 4350 == 6_000_000


# ring -> (arrival ring, timer, seq, moment, flight seconds, speed) for T4.2
T4_2_FINISHED = {
    "UA-26-0001": ("UA-26-0001", "T1", 1, "07:12:30", 4350, Fraction(40000, 29)),
    "UA-26-0002": ("UA-26-0002", "T1", 4, "07:20:00", 4800, Fraction(1250)),
    "UA-26-0003": ("UA-26-0003", "T2", 11, "07:30:00", 5400, Fraction(4000, 3)),
    "UA-26-0004": ("UA-26-0004", "T2", 13, "08:00:00", 7200, Fraction(1000)),
    "UA-26-0006": ("UA-26-0006", "T3", 5, "08:05:00", 7500, Fraction(720)),
    "UA-26-0007": ("UA-26-0007", "T4", 3, "08:00:00", 7200, Fraction(1250)),
    "UA-26-0008": ("UA-26-0208", "T1", 20, "07:40:00", 6000, Fraction(1000)),
    "UA-26-0009": ("UA-26-0009", "T1", 21, "06:51:12", 3072, Fraction(15625, 8)),
    "UA-26-0010": ("UA-26-0010", "T6", 1, "09:20:00", 12000, Fraction(246913, 200)),
}


def test_t4_2_all_of_r1() -> None:
    races, events, replacements = load_fa()
    outcome = compute_race(races["R1"], events, replacements)
    assert [e.ring for e in outcome.entries] == [f"UA-26-{n:04d}" for n in range(1, 13)]
    assert "UA-26-0999" not in statuses(outcome)
    for result in outcome.entries:
        assert result.doubtful is False
        if result.ring in T4_2_FINISHED:
            arrival_ring, timer, seq, hms, seconds, speed = T4_2_FINISHED[result.ring]
            assert result.status == "finished", result.ring
            assert (result.arrival_ring, result.timer_id, result.seq) == (arrival_ring, timer, seq)
            assert result.arrived_at == day26(hms)
            assert result.flight_us == seconds * 1_000_000
            assert result.speed == speed
        else:
            assert result.status == {
                "UA-26-0005": "clock_unknown",
                "UA-26-0011": "no_arrival",  # the arrival has race_id R0
                "UA-26-0012": "no_arrival",  # ring UA-26-0112 is in no class
            }[result.ring]
            assert result.speed is None and result.arrival_ring is None
    assert outcome.anomalies == ()


def test_t4_3_replacements_are_needed_for_the_old_ring() -> None:
    races, events, replacements = load_fa()
    for given in ([], replacements[:1]):
        outcome = compute_race(races["R1"], events, given)
        assert statuses(outcome)["UA-26-0008"] == "no_arrival"
    assert statuses(compute_race(races["R1"], events, replacements))["UA-26-0008"] == "finished"


def test_t4_4_arrival_not_after_release_is_not_a_result() -> None:
    events = [
        arrival("TA", 1, "X-1", day26("05:50:00")),
        arrival("TA", 2, "X-1", day26("06:00:00")),
    ]
    assert one_bird(events).status == "only_before_release"


def test_t4_5_one_second_after_release_no_upper_limit_of_speed() -> None:
    result = one_bird([arrival("TA", 1, "X-1", day26("06:00:01"))])
    assert result.status == "finished"
    assert result.flight_us == 1_000_000
    assert result.speed == 6_000_000


def test_t4_6_entries_without_usable_distance() -> None:
    race = make_race(
        [("X-1", "L9"), ("X-2", "L0"), ("X-3", "LN"), ("X-4", "LA")],
        {"L0": "0", "LN": "-5", "LA": "100000"},
    )
    events = [arrival("T", i, f"X-{i}", T0720) for i in range(1, 5)]
    result = {e.ring: e for e in compute_race(race, events, []).entries}
    assert [result[f"X-{i}"].status for i in (1, 2, 3)] == ["no_distance"] * 3
    assert result["X-4"].status == "finished" and result["X-4"].speed == 1250


def test_t4_7_duplicate_entry_ring_first_entry_counts() -> None:
    race = make_race([("X-1", "LA"), ("X-1", "LB")], {"LA": "100000", "LB": "200000"})
    outcome = compute_race(race, [arrival("T", 1, "X-1", T0720)], [])
    assert len(outcome.entries) == 1
    assert outcome.entries[0].speed == 1250
    assert outcome.anomalies == (Anomaly("duplicate_entry_ring", ring="X-1"),)


def test_t4_8_ring_of_another_entry_is_not_taken_over() -> None:
    race = make_race([("X-1", "LA"), ("X-2", "LA")], LA)
    outcome = compute_race(race, [arrival("T", 1, "X-2", T0720)], [RingReplacement("X-1", "X-2")])
    result = {e.ring: e for e in outcome.entries}
    assert result["X-2"].status == "finished" and result["X-2"].speed == 1250
    assert result["X-1"].status == "no_arrival"


def test_t4_9_control_for_t4_8_arrival_with_the_replaced_ring() -> None:
    race = make_race([("X-1", "LA")], LA)
    outcome = compute_race(race, [arrival("T", 1, "X-2", T0720)], [RingReplacement("X-1", "X-2")])
    result = outcome.entries[0]
    assert result.status == "finished" and result.speed == 1250
    assert result.arrival_ring == "X-2"


def test_t4_10_earliest_arrival_wins_whatever_the_timer() -> None:
    events = [arrival("TA", 5, "X-1", day26("07:30:00")), arrival("TB", 9, "X-1", T0720)]
    result = one_bird(events)
    assert (result.timer_id, result.seq, result.speed) == ("TB", 9, Fraction(1250))


def test_t4_10_equal_moments_smaller_timer_id_then_smaller_seq() -> None:
    result = one_bird([arrival("TB", 1, "X-1", T0720), arrival("TA", 9, "X-1", T0720)])
    assert (result.timer_id, result.seq) == ("TA", 9)
    result = one_bird([arrival("TA", 9, "X-1", T0720), arrival("TA", 5, "X-1", T0720)])
    assert (result.timer_id, result.seq) == ("TA", 5)


def test_t4_11_fractional_seconds() -> None:
    result = one_bird([arrival("T", 1, "X-1", us("2026-06-01T07:12:30.500Z"))])
    assert result.flight_us == 4_350_500_000
    assert result.speed == Fraction(12_000_000, 8701)


def test_t4_12_fractional_meters() -> None:
    assert one_bird([arrival("T", 1, "X-1", T0720)], "100000.5").speed == Fraction(200001, 160)


def test_t4_13_doubtful_when_a_later_check_could_move_the_arrival() -> None:
    races, events, replacements = load_fa()
    result = compute_race(races["R3"], events, replacements).entries[0]
    assert result.status == "finished"
    assert result.arrived_at == day26("08:05:00")
    assert result.speed == 720
    assert result.doubtful is True


def test_t4_14_unknown_arrival_of_the_same_timer_with_larger_seq_is_not_doubtful() -> None:
    events = [
        arrival("T9", 1, "X-1", T0720),
        power_on(2, "T9"),
        arrival("T9", 3, "X-1", day00("00:30:00")),
    ]
    result = one_bird(events)
    assert result.status == "finished" and result.speed == 1250
    assert result.doubtful is False


def test_t4_15_unknown_arrival_of_another_timer_is_doubtful() -> None:
    events = [
        arrival("T9", 1, "X-1", T0720),
        power_on(1, "TZ"),
        arrival("TZ", 2, "X-1", day00("00:30:00")),
    ]
    result = one_bird(events)
    assert result.status == "finished" and result.speed == 1250
    assert result.doubtful is True


def test_t4_15_unknown_arrival_of_the_same_timer_with_smaller_seq_is_doubtful() -> None:
    events = [
        power_on(1, "T9"),
        arrival("T9", 2, "X-1", day00("00:30:00")),  # unknown: no check in its segment
        power_on(3, "T9"),
        clock_check(4, day00("00:10:00"), day26("07:00:00"), "T9"),
        arrival("T9", 5, "X-1", day00("00:20:00")),  # known: 07:10:00
    ]
    result = one_bird(events)
    assert result.status == "finished" and result.seq == 5
    assert result.doubtful is True


def test_t4_16_arrivals_that_do_not_belong_to_the_race() -> None:
    events = [
        arrival("T", 1, "X-1", T0720, race_id=None),
        arrival("T", 2, "X-1", T0720, race_id="OTHER"),
        arrival("T", 3, None, T0720),
    ]
    assert one_bird(events).status == "no_arrival"


def test_t4_17_p10_five_states() -> None:
    races, events, _ = load_fa()
    r2 = races["R2"]
    arr = next(e for e in events if e.timer_id == "T7" and e.seq == 2)
    po1 = power_on(1, "T7")
    po3 = power_on(3, "T7")
    chk = clock_check(4, day00("01:00:00"), day26("08:10:00"), "T7")
    states = [[arr], [po1, arr], [arr, chk], [po1, arr, chk], [po1, arr, po3, chk]]
    expected = ["only_before_release", "clock_unknown", "finished", "finished", "clock_unknown"]
    for given, status in zip(states, expected, strict=True):
        result = compute_race(r2, given, []).entries[0]
        assert result.status == status
        if status == "finished":
            assert result.speed == 1000


def test_t4_18_two_checks_with_different_offsets_are_an_anomaly() -> None:
    events = [
        power_on(1),
        clock_check(3, day00("00:10:00"), day26("07:00:00")),
        clock_check(6, day00("00:40:00"), day26("07:30:10")),
        arrival("T1", 4, "X-1", day00("00:20:00")),
    ]
    race = make_race([("X-1", "LA")], LA)
    outcome = compute_race(race, events, [])
    assert outcome.entries[0].status == "finished"
    assert outcome.entries[0].arrived_at == day26("07:10:10")
    assert outcome.anomalies == (Anomaly("inconsistent_clock_checks", None, "T1", 1),)


def test_t4_18_no_anomaly_for_equal_offsets_or_for_other_races() -> None:
    same = [
        power_on(1),
        clock_check(3, day00("00:10:00"), day26("07:00:00")),
        clock_check(6, day00("00:40:00"), day26("07:30:00")),
        arrival("T1", 4, "X-1", day00("00:20:00")),
    ]
    race = make_race([("X-1", "LA")], LA)
    assert compute_race(race, same, []).anomalies == ()
    other_race = [*same[:3], arrival("T1", 4, "X-1", day00("00:20:00"), race_id="OTHER")]
    other_race[1:3] = [
        clock_check(3, day00("00:10:00"), day26("07:00:00")),
        clock_check(6, day00("00:40:00"), day26("07:30:10")),
    ]
    assert compute_race(race, other_race, []).anomalies == ()


def test_t4_18_anomaly_once_per_segment_and_first_segment_has_no_start() -> None:
    events = [
        clock_check(3, day00("00:10:00"), day26("07:00:00")),  # first segment: no power_on before
        clock_check(6, day00("00:40:00"), day26("07:30:10")),
        arrival("T1", 4, "X-1", day00("00:20:00")),
        arrival("T1", 5, "X-1", day00("00:30:00")),  # same segment: still one anomaly
    ]
    outcome = compute_race(make_race([("X-1", "LA")], LA), events, [])
    assert outcome.anomalies == (Anomaly("inconsistent_clock_checks", None, "T1", None),)


def test_t4_19_order_of_the_input_lists_does_not_matter() -> None:
    races, events, replacements = load_fa()
    expected = compute_race(races["R1"], events, replacements)
    for seed in range(200):
        rng = random.Random(seed)
        shuffled_events, shuffled_replacements = list(events), list(replacements)
        rng.shuffle(shuffled_events)
        rng.shuffle(shuffled_replacements)
        got = compute_race(races["R1"], shuffled_events, shuffled_replacements)
        assert got == expected, f"seed={seed}"


def test_t4_20_all_digits_of_meters_are_used() -> None:
    race = make_race(
        [("X-1", "LA"), ("X-2", "LB"), ("X-3", "LC")],
        {"LA": "100000.4999999", "LB": "467263.0263022822", "LC": "33333.333333333336"},
    )
    events = [
        arrival("T", 1, "X-1", day26("07:40:00")),
        arrival("T", 2, "X-2", day26("12:00:00")),
        arrival("T", 3, "X-3", T0720),
    ]
    got = {e.ring: e for e in compute_race(race, events, []).entries}
    assert all(e.status == "finished" for e in got.values())
    assert got["X-1"].speed == Fraction(1000004999999, 1000000000)
    assert got["X-2"].speed == Fraction(2336315131511411, 1800000000000)
    assert got["X-3"].speed == Fraction(4166666666666667, 10000000000000)


@pytest.mark.timeout(5)
def test_t4_21_limits_of_the_calculation() -> None:
    meters = [
        "999999999999999999999999999999",
        "1e-30",
        "1e30",
        "9e-31",
        "1e400",
        "1e999999999",
    ]
    race = make_race(
        [(f"X-{i}", f"L{i}") for i in range(6)], {f"L{i}": m for i, m in enumerate(meters)}
    )
    events = [arrival("T", i, f"X-{i}", T0720) for i in range(6)]
    got = compute_race(race, events, []).entries
    assert [e.status for e in got] == ["finished", "finished"] + ["no_distance"] * 4
    assert got[0].speed == Fraction(10**30 - 1, 80)
    assert got[1].speed == Fraction(1, 80 * 10**30)


@pytest.mark.timeout(5)
def test_t4_22_b_a_million_digit_distance_is_no_distance_at_once() -> None:
    race = make_race([(f"r{i}", "LA") for i in range(2500)], {"LA": "1." + "7" * 1_000_000})
    start = time.perf_counter()
    outcome = compute_race(race, [], [])
    assert time.perf_counter() - start < 1
    assert {e.status for e in outcome.entries} == {"no_distance"}
    assert len(outcome.entries) == 2500


def test_t4_25_one_distance_is_converted_once_per_race(monkeypatch: pytest.MonkeyPatch) -> None:
    race = make_race([("X-1", "LA"), ("X-2", "LA"), ("X-3", "LA")], {"LA": "100000"})
    events = [arrival("T1", n, f"X-{n}", day26("07:20:00")) for n in (1, 2, 3)]
    expected = compute_race(race, events, [])
    calls: list[str] = []

    def counting(token: str) -> Fraction | None:
        calls.append(token)
        return meters_value(token)

    monkeypatch.setattr("pigeon.core.race.meters_value", counting)
    assert compute_race(race, events, []) == expected
    assert calls == ["100000"]


def test_t4_23_ring_classes_are_built_once() -> None:
    race = make_race([(f"r{i}", "LA") for i in range(20_000)], LA)
    replacements = [RingReplacement(f"x{i}", f"y{i}") for i in range(2000)]
    start = time.perf_counter()
    outcome = compute_race(race, [], replacements)
    assert time.perf_counter() - start < 3
    assert len(outcome.entries) == 20_000
    assert {e.status for e in outcome.entries} == {"no_arrival"}


def test_t4_24_arrivals_are_found_by_ring() -> None:
    race = make_race([(f"r{i}", "LA") for i in range(30_000)], LA)
    release = day26("06:00:00")
    events = [clock_check(0, release, release)]  # zero offset: the clock tells the true time
    events += [
        arrival("T", i + 1, f"r{i}", release + (3600 + i) * 1_000_000, "R") for i in range(5000)
    ]
    start = time.perf_counter()
    outcome = compute_race(race, events, [])
    assert time.perf_counter() - start < 3
    finished = [e for e in outcome.entries if e.status == "finished"]
    assert len(finished) == 5000
    assert {e.status for e in outcome.entries} == {"finished", "no_arrival"}
    for e in finished:
        assert e.flight_us is not None
        assert e.ring == f"r{e.flight_us // 1_000_000 - 3600}"  # each ring got its own arrival
