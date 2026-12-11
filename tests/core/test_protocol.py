"""Step 5: to_protocol and speed_token (T5.1 ... T5.8). Tokens are compared as raw text."""

import json
import re
from fractions import Fraction

import pytest

from pigeon.core.model import RaceOutcome
from pigeon.core.protocol import speed_token, to_protocol
from pigeon.core.race import compute_race
from tests.support import arrival, day26, load_fa, make_race

T0720 = day26("07:20:00")


def rows(text: str) -> list[tuple[str, str]]:
    """(ring, raw speed text) per element; fails if an element has other fields than the two."""
    parsed = json.loads(text, parse_float=str, parse_int=str)
    assert all(set(item) == {"ring", "speed_m_per_min"} for item in parsed)
    return [(item["ring"], item["speed_m_per_min"]) for item in parsed]


def outcome_of(
    entries: list[tuple[str, str]], distances: dict[str, str], events_at: dict[str, str]
) -> RaceOutcome:
    """Race released at 06:00:00; each ring arrives at the given time of day on the same day."""
    race = make_race(entries, distances)
    events = [arrival("T", i, ring, day26(hms)) for i, (ring, hms) in enumerate(events_at.items())]
    return compute_race(race, events, [])


def test_t5_1_r1_from_f_a() -> None:
    races, events, replacements = load_fa()
    text = to_protocol(compute_race(races["R1"], events, replacements))
    assert rows(text) == [
        ("UA-26-0009", "1953.13"),
        ("UA-26-0001", "1379.31"),
        ("UA-26-0003", "1333.33"),
        ("UA-26-0002", "1250.00"),
        ("UA-26-0007", "1250.00"),
        ("UA-26-0010", "1234.57"),
        ("UA-26-0004", "1000.00"),
        ("UA-26-0008", "1000.00"),
        ("UA-26-0006", "720.00"),
    ]


def test_t5_1_the_other_races_of_f_a() -> None:
    races, events, replacements = load_fa()
    assert rows(to_protocol(compute_race(races["R2"], events, replacements))) == [
        ("UA-26-0020", "1000.00")
    ]
    assert rows(to_protocol(compute_race(races["R3"], events, replacements))) == [
        ("UA-26-0030", "720.00")
    ]


@pytest.mark.parametrize(
    ("meters", "seconds", "token"),
    [
        ("100000", 3072, "1953.13"),
        ("246913", 12000, "1234.57"),
        ("50001", 12000, "250.01"),
        ("50004", 9600, "312.53"),
        ("50002", 8000, "375.02"),
    ],
)
def test_t5_2_rounding(meters: str, seconds: int, token: str) -> None:
    race = make_race([("X-1", "LA")], {"LA": meters})
    at = day26("06:00:00") + seconds * 1_000_000
    outcome = compute_race(race, [arrival("T", 1, "X-1", at)], [])
    assert rows(to_protocol(outcome)) == [("X-1", token)]


def test_t5_3_equal_speeds_are_ordered_by_ring_not_by_entry_order() -> None:
    outcome = outcome_of(
        [("B-2", "LA"), ("A-1", "LA")], {"LA": "100000"}, {"B-2": "07:20:00", "A-1": "07:20:00"}
    )
    assert [e.ring for e in outcome.entries] == ["B-2", "A-1"]
    assert rows(to_protocol(outcome)) == [("A-1", "1250.00"), ("B-2", "1250.00")]


def test_t5_4_sorted_by_exact_speed_not_by_the_rounded_one() -> None:
    outcome = outcome_of(
        [("A-1", "LA"), ("B-2", "LB")],
        {"LA": "1000001", "LB": "1000004"},
        {"A-1": "22:40:00", "B-2": "22:40:00"},
    )
    assert rows(to_protocol(outcome)) == [("B-2", "1000.00"), ("A-1", "1000.00")]


def test_t5_5_format_of_the_raw_text() -> None:
    races, events, replacements = load_fa()
    one_second = compute_race(
        make_race([("X-1", "LA")], {"LA": "100000"}),
        [arrival("T", 1, "X-1", day26("06:00:01"))],
        [],
    )
    for outcome in (compute_race(races["R1"], events, replacements), one_second):
        text = to_protocol(outcome)
        numbers = re.findall(r'"speed_m_per_min":([^,}]*)', text)
        assert numbers and all(re.fullmatch(r"[0-9]+\.[0-9]{2}", n) for n in numbers), text
    assert '"speed_m_per_min":6000000.00' in to_protocol(one_second)


def test_t5_6_nothing_finished_is_an_empty_array() -> None:
    races, _, _ = load_fa()
    assert to_protocol(compute_race(races["R1"], [], [])) == "[]"


def test_t5_7_ring_with_quote_backslash_and_cyrillic() -> None:
    ring = 'К"1\\'
    outcome = outcome_of([(ring, "LA")], {"LA": "100000"}, {ring: "07:20:00"})
    text = to_protocol(outcome)
    assert json.loads(text) == [{"ring": ring, "speed_m_per_min": 1250.0}]
    assert rows(text) == [(ring, "1250.00")]


def test_t5_8_tokens_for_t4_20() -> None:
    race = make_race(
        [("X-1", "LA"), ("X-2", "LB"), ("X-3", "LC")],
        {"LA": "100000.4999999", "LB": "467263.0263022822", "LC": "33333.333333333336"},
    )
    events = [
        arrival("T", 1, "X-1", day26("07:40:00")),
        arrival("T", 2, "X-2", day26("12:00:00")),
        arrival("T", 3, "X-3", T0720),
    ]
    assert rows(to_protocol(compute_race(race, events, []))) == [
        ("X-2", "1297.95"),
        ("X-1", "1000.00"),
        ("X-3", "416.67"),
    ]


def test_t5_8_tokens_for_the_limits_of_t4_21() -> None:
    race = make_race(
        [("X-1", "LA"), ("X-2", "LB")],
        {"LA": "999999999999999999999999999999", "LB": "1e-30"},
    )
    events = [arrival("T", 1, "X-1", T0720), arrival("T", 2, "X-2", T0720)]
    assert rows(to_protocol(compute_race(race, events, []))) == [
        ("X-1", "12499999999999999999999999999.99"),
        ("X-2", "0.00"),
    ]


@pytest.mark.parametrize(
    ("speed", "token"),
    [
        (Fraction(1), "1.00"),
        (Fraction(1, 200), "0.01"),  # exactly one half of a cent: half up
        (Fraction(1, 201), "0.00"),
        (Fraction(249, 200), "1.25"),
        (Fraction(1250), "1250.00"),
        (Fraction(10**6) * 6, "6000000.00"),
        (Fraction(123456, 100), "1234.56"),
    ],
)
def test_speed_token_rounds_half_up_in_exact_arithmetic(speed: Fraction, token: str) -> None:
    assert speed_token(speed) == token
