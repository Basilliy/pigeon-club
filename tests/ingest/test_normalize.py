"""Step 6: normalize (T6.1 ... T6.8). Times are checked through the `clock` of an `arrival`."""

import json
import time
from typing import Any

import pytest

from pigeon.core.model import Entry, Invalid, Normalized, Race, RingReplacement, TimerEvent
from pigeon.core.moments import format_moment, parse_moment
from pigeon.ingest import is_identifier, normalize
from tests.support import day26, us

ARRIVAL: dict[str, Any] = {
    "type": "arrival",
    "timer_id": "T1",
    "seq": 1,
    "race_id": "R1",
    "ring": "UA-26-0001",
    "clock": "2026-06-01T07:12:30Z",
}
RACE: dict[str, Any] = {
    "type": "race",
    "race_id": "R1",
    "release_at": "2026-06-01T06:00:00Z",
    "entries": [{"ring": "UA-26-0001", "loft_id": "L1"}],
    "distances_m": {"L1": 100000},
}
POWER_ON: dict[str, Any] = {
    "type": "power_on",
    "timer_id": "T2",
    "seq": 10,
    "clock": "2000-01-01T00:00:00Z",
}
CLOCK_CHECK: dict[str, Any] = {
    "type": "clock_check",
    "timer_id": "T2",
    "seq": 12,
    "clock": "2000-01-01T01:00:00Z",
    "true_time": "2026-06-01T07:50:00Z",
}
RING_REPLACED: dict[str, Any] = {
    "type": "ring_replaced",
    "old_ring": "UA-26-0008",
    "new_ring": "UA-26-0108",
}


def body(event: dict[str, Any]) -> bytes:
    return json.dumps(event).encode()


def accepted(data: bytes) -> Normalized:
    result = normalize(data)
    assert isinstance(result, Normalized), result
    return result


def timer(result: Normalized) -> TimerEvent:
    assert isinstance(result.event, TimerEvent)
    return result.event


def test_t6_1_arrival_from_the_analysis() -> None:
    result = accepted(body(ARRIVAL))
    assert result.event == TimerEvent(
        "T1", 1, "arrival", clock=1780297950000000, race_id="R1", ring="UA-26-0001"
    )
    assert result.key() == ("T1", 1)
    assert result.warnings == ()
    assert result.raw == body(ARRIVAL).decode()


def test_t6_2_other_four_events_of_the_analysis() -> None:
    race = accepted(body(RACE))
    assert race.event == Race(
        "R1", day26("06:00:00"), (Entry("UA-26-0001", "L1"),), {"L1": "100000"}
    )
    assert race.key() == ("R1",)
    power_on = accepted(body(POWER_ON))
    assert power_on.event == TimerEvent("T2", 10, "power_on", clock=us("2000-01-01T00:00:00Z"))
    assert power_on.key() == ("T2", 10)
    check = accepted(body(CLOCK_CHECK))
    assert check.event == TimerEvent(
        "T2", 12, "clock_check", clock=us("2000-01-01T01:00:00Z"), true_time=day26("07:50:00")
    )
    assert check.key() == ("T2", 12)
    replaced = accepted(body(RING_REPLACED))
    assert replaced.event == RingReplacement("UA-26-0008", "UA-26-0108")
    assert replaced.key() == ("UA-26-0008", "UA-26-0108")
    for result in (race, power_on, check, replaced):
        assert result.warnings == ()


@pytest.mark.parametrize(
    ("text", "microseconds", "warnings"),
    [
        ("2026-06-01T10:12:30+03:00", 1780297950000000, ()),
        ("2026-06-01T07:12:30", 1780297950000000, ()),
        ("2026-06-01T07:12:30.5Z", 1780297950500000, ()),
        (
            "2026-06-01T07:12:30.123456789Z",
            1780297950123456,
            ("time_truncated_to_microseconds",),
        ),
        ("0001-01-01T00:00:00Z", -62135596800000000, ()),
        ("9999-12-31T23:59:59.999999Z", 253402300799999999, ()),
        ("1969-12-31T23:59:59Z", -1000000, ()),
        ("2000-02-29T12:00:00Z", 951825600000000, ()),
        ("2026-06-01T07:12:30-02:30", 1780306950000000, ()),
        ("2026-06-01T07:12:30.000000Z", 1780297950000000, ()),
    ],
)
def test_t6_3_times(text: str, microseconds: int, warnings: tuple[str, ...]) -> None:
    result = accepted(body({**ARRIVAL, "clock": text}))
    assert timer(result).clock == microseconds
    assert result.warnings == warnings


def test_t6_4_ids_and_seq() -> None:
    result = accepted(body({**ARRIVAL, "timer_id": 7, "race_id": 12}))
    assert timer(result).timer_id == "7"
    assert timer(result).race_id == "12"
    # numbers go through the text of the body: no float, no rounding
    big = accepted(b'{"type":"power_on","timer_id":"T1","seq":9007199254740993}')
    assert timer(big).seq == 9007199254740993
    assert timer(accepted(b'{"type":"power_on","timer_id":"T1","seq":-3}')).seq == -3
    assert timer(accepted(b'{"type":"power_on","timer_id":"T1","seq":1.0}')).seq == 1
    assert timer(accepted(b'{"type":"power_on","timer_id":"T1","seq":1e3}')).seq == 1000
    lo = accepted(b'{"type":"power_on","timer_id":"T1","seq":-9223372036854775808}')
    assert timer(lo).seq == -(2**63)
    hi = accepted(b'{"type":"power_on","timer_id":"T1","seq":9223372036854775807}')
    assert timer(hi).seq == 2**63 - 1
    spaced = accepted(body({**ARRIVAL, "ring": "UA-26-0001 "}))
    assert timer(spaced).ring == "UA-26-0001 "
    duplicate_key = accepted(b'{"type":"power_on","timer_id":"T1","seq":1,"seq":2}')
    assert duplicate_key.key() == ("T1", 2)
    assert timer(accepted(b'{"type":"power_on","timer_id":-5,"seq":1}')).timer_id == "-5"
    # the id is the same whether it came as a number or as a string (a key of `distances_m`)
    race = accepted(
        b'{"type":"race","race_id":1,"release_at":"2026-06-01T06:00:00Z",'
        b'"entries":[{"ring":"A","loft_id":1}],"distances_m":{"1":5}}'
    )
    assert isinstance(race.event, Race)
    assert race.event.entries == (Entry("A", "1"),)
    assert race.event.race_id == "1"


def test_t6_5_warnings() -> None:
    no_race = {k: v for k, v in ARRIVAL.items() if k != "race_id"}
    result = accepted(body(no_race))
    assert timer(result).race_id is None
    assert result.warnings == ("arrival_without_race_id",)
    null_ring = accepted(body({**ARRIVAL, "ring": None}))
    assert timer(null_ring).ring is None
    assert null_ring.warnings == ("arrival_without_ring",)
    bad_race = accepted(body({**ARRIVAL, "race_id": ""}))
    assert bad_race.warnings == ("arrival_without_race_id",)
    bare = {"type": "arrival", "timer_id": "T1", "seq": 1, "clock": ARRIVAL["clock"]}
    both = accepted(body(bare))
    assert both.warnings == ("arrival_without_race_id", "arrival_without_ring")
    no_clock = accepted(b'{"type":"power_on","timer_id":"T2","seq":10}')
    assert timer(no_clock).clock is None
    assert no_clock.warnings == ("power_on_clock_ignored",)
    bad_clock = accepted(body({**POWER_ON, "clock": "вчора"}))
    assert timer(bad_clock).clock is None
    assert bad_clock.warnings == ("power_on_clock_ignored",)
    assert bad_clock.key() == ("T2", 10)  # the seq is still a segment boundary
    truncated = accepted(body({**CLOCK_CHECK, "clock": "2000-01-01T01:00:00.1234567Z",
                               "true_time": "2026-06-01T07:50:00.1234567Z"}))
    assert truncated.warnings == ("time_truncated_to_microseconds",)  # once, not twice


def test_t6_6_race_shapes() -> None:
    empty = accepted(body({**RACE, "entries": []}))
    assert isinstance(empty.event, Race)
    assert empty.event.entries == ()
    odd = accepted(
        body({**RACE, "distances_m": {"L1": 100000.5, "L2": 1e5, "L3": 0, "L4": -5}, "note": "x"})
    )
    assert isinstance(odd.event, Race)
    assert odd.event.distances == {"L1": "100000.5", "L2": "100000.0", "L3": "0", "L4": "-5"}


METERS = [
    "1.1234567",
    "100000.4999999",
    "467263.0263022822",
    "33333.333333333336",
    "0.1234567890123456789012345678901234567890",
    "100000000000000000000000000000000000000",
    "1e400",
    "1e-400",
    "1e999999999",
    "1e9999999999999999999",
    "1E+5",
    "0",
    "-0.0",
    "-5",
]


@pytest.mark.timeout(5)
@pytest.mark.parametrize("token", METERS)
def test_t6_8_meters_keep_every_digit(token: str) -> None:
    text = (
        '{"type":"race","race_id":"R1","release_at":"2026-06-01T06:00:00Z",'
        f'"entries":[],"distances_m":{{"L1":{token}}}}}'
    )
    result = accepted(text.encode())
    assert isinstance(result.event, Race)
    assert result.event.distances["L1"] == token


def replace(event: dict[str, Any], **fields: Any) -> bytes:
    return body({**event, **fields})


def drop(event: dict[str, Any], name: str) -> bytes:
    return body({k: v for k, v in event.items() if k != name})


T6_7_CASES: list[tuple[bytes, str]] = [
    (b"", "invalid_json"),
    (b"{", "invalid_json"),
    (b"\xff\xfe{}", "invalid_json"),
    (b'{"type":"race","race_id":"\xff"}', "invalid_json"),
    (b'{"a":NaN}', "invalid_json"),
    (b'{"a":Infinity}', "invalid_json"),
    (b'{"a":-Infinity}', "invalid_json"),
    (b"\xef\xbb\xbf" + body(ARRIVAL), "invalid_json"),
    (b'{"a":' * 100000 + b"1" + b"}" * 100000, "invalid_json"),
    (b'[{"type":"race"}]', "not_an_object"),
    (b'"x"', "not_an_object"),
    (b"null", "not_an_object"),
    (b"5", "not_an_object"),
    (b"{}", "unknown_type"),
    (replace(ARRIVAL, type="Arrival"), "unknown_type"),
    (replace(ARRIVAL, type=5), "unknown_type"),
    (replace(ARRIVAL, type=None), "unknown_type"),
    (drop(ARRIVAL, "timer_id"), "invalid_field:timer_id"),
    (replace(ARRIVAL, timer_id=""), "invalid_field:timer_id"),
    (replace(ARRIVAL, timer_id="x" * 256), "invalid_field:timer_id"),
    (replace(ARRIVAL, timer_id="a\x00b"), "invalid_field:timer_id"),
    (
        b'{"type":"arrival","timer_id":"\\ud800","seq":1,"clock":"2026-06-01T07:12:30Z"}',
        "invalid_field:timer_id",
    ),
    (
        b'{"type":"arrival","timer_id":7.0,"seq":1,"clock":"2026-06-01T07:12:30Z"}',
        "invalid_field:timer_id",
    ),
    (
        b'{"type":"arrival","timer_id":7e0,"seq":1,"clock":"2026-06-01T07:12:30Z"}',
        "invalid_field:timer_id",
    ),
    (replace(ARRIVAL, timer_id=True), "invalid_field:timer_id"),
    (replace(ARRIVAL, timer_id=None), "invalid_field:timer_id"),
    (replace(ARRIVAL, timer_id=["T1"]), "invalid_field:timer_id"),
    (drop(ARRIVAL, "seq"), "invalid_field:seq"),
    (replace(ARRIVAL, seq="12"), "invalid_field:seq"),
    (replace(ARRIVAL, seq=1.5), "invalid_field:seq"),
    (replace(ARRIVAL, seq=9223372036854775808), "invalid_field:seq"),
    (replace(ARRIVAL, seq=-9223372036854775809), "invalid_field:seq"),
    (replace(ARRIVAL, seq=True), "invalid_field:seq"),
    (replace(ARRIVAL, seq=False), "invalid_field:seq"),
    (replace(ARRIVAL, seq=None), "invalid_field:seq"),
    (
        b'{"type":"arrival","timer_id":"T1","seq":1e999999999,"clock":"2026-06-01T07:12:30Z"}',
        "invalid_field:seq",
    ),
    (
        b'{"type":"arrival","timer_id":"T1","clock":"2026-06-01T07:12:30Z","seq":1'
        + b"0" * 6000
        + b"}",
        "invalid_field:seq",
    ),
    (drop(ARRIVAL, "clock"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-02-30T00:00:00Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01 07:12:30Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T07:12:60Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T24:00:00Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01t07:12:30Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T07:12:30z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T07:12:30.Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T07:12:30+0300"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T07:12:30+24:00"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2026-06-01T07:12:30Z\n"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="２０２６-06-01T07:12:30Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="2023-02-29T00:00:00Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="0000-12-31T23:59:59Z"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="0001-01-01T00:00:00+03:00"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="9999-12-31T23:59:59-03:00"), "invalid_field:clock"),
    (replace(ARRIVAL, clock="вчора"), "invalid_field:clock"),
    (replace(ARRIVAL, clock=5), "invalid_field:clock"),
    (replace(ARRIVAL, clock=None), "invalid_field:clock"),
    (drop(CLOCK_CHECK, "true_time"), "invalid_field:true_time"),
    (replace(CLOCK_CHECK, true_time="вчора"), "invalid_field:true_time"),
    (drop(CLOCK_CHECK, "clock"), "invalid_field:clock"),
    (drop(POWER_ON, "timer_id"), "invalid_field:timer_id"),
    (drop(POWER_ON, "seq"), "invalid_field:seq"),
    (drop(RING_REPLACED, "new_ring"), "invalid_field:new_ring"),
    (replace(RING_REPLACED, old_ring=""), "invalid_field:old_ring"),
    (drop(RACE, "race_id"), "invalid_field:race_id"),
    (drop(RACE, "release_at"), "invalid_field:release_at"),
    (replace(RACE, release_at="вчора"), "invalid_field:release_at"),
    (drop(RACE, "entries"), "invalid_field:entries"),
    (replace(RACE, entries={"ring": "A", "loft_id": "L1"}), "invalid_field:entries"),
    (replace(RACE, entries=["UA-26-0001"]), "invalid_field:entries"),
    (replace(RACE, entries=[{"loft_id": "L1"}]), "invalid_field:entries"),
    (replace(RACE, entries=[{"ring": "A"}]), "invalid_field:entries"),
    (replace(RACE, entries=[{"ring": "", "loft_id": "L1"}]), "invalid_field:entries"),
    (replace(RACE, entries=[{"ring": "A", "loft_id": 1.5}]), "invalid_field:entries"),
    (drop(RACE, "distances_m"), "invalid_field:distances_m"),
    (replace(RACE, distances_m=[100000]), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"L1": "100000"}), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"L1": None}), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"L1": True}), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"L1": {}}), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"L1": [1]}), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"": 5}), "invalid_field:distances_m"),
    (replace(RACE, distances_m={"x" * 256: 5}), "invalid_field:distances_m"),
]


@pytest.mark.timeout(5)
@pytest.mark.parametrize(("data", "reason"), T6_7_CASES)
def test_t6_7_invalid(data: bytes, reason: str) -> None:
    assert normalize(data) == Invalid(reason)


def test_extra_fields_are_ignored_and_raw_is_kept_as_is() -> None:
    text = ' { "type" : "ring_replaced",\n "old_ring":"A", "new_ring":"B", "extra":[1,2] } '
    result = accepted(text.encode())
    assert result.event == RingReplacement("A", "B")
    assert result.raw == text


@pytest.mark.timeout(5)
def test_t6_10_the_metres_text_is_at_most_100_characters() -> None:
    def race(token: str) -> bytes:
        return (
            '{"type":"race","race_id":"R1","release_at":"2026-06-01T06:00:00Z",'
            f'"entries":[],"distances_m":{{"L1":{token}}}}}'
        ).encode()

    at_limit = "1." + "7" * 98  # 100 characters
    result = accepted(race(at_limit))
    assert isinstance(result.event, Race)
    assert result.event.distances["L1"] == at_limit
    assert normalize(race(at_limit + "7")) == Invalid("invalid_field:distances_m")  # 101
    start = time.perf_counter()
    assert normalize(race("1." + "7" * 1_000_000)) == Invalid("invalid_field:distances_m")
    assert time.perf_counter() - start < 1


def test_is_identifier_is_the_rule_of_r5() -> None:
    assert is_identifier("R 1") and is_identifier("а" * 255) and is_identifier("7")
    assert not is_identifier("") and not is_identifier("a" * 256)
    assert not is_identifier("a\x00b") and not is_identifier("\x00")
    assert not is_identifier("\ud800")  # a lone surrogate does not encode to UTF-8


@pytest.mark.parametrize(
    ("moment", "text"),
    [
        (0, "1970-01-01T00:00:00Z"),
        (1780297950000000, "2026-06-01T07:12:30Z"),
        (1780297950500000, "2026-06-01T07:12:30.5Z"),
        (1780297950123456, "2026-06-01T07:12:30.123456Z"),
        (-62135596800000000, "0001-01-01T00:00:00Z"),
        (253402300799999999, "9999-12-31T23:59:59.999999Z"),
    ],
)
def test_t6_9_format_moment(moment: int, text: str) -> None:
    assert format_moment(moment) == text
    assert parse_moment(format_moment(moment)) == (moment, ())
