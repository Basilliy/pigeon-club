"""Step 7: POST /events and GET /api/v1/conflicts (T7.1 ... T7.19) on the real test-db."""

import json
import threading
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
import psycopg
import pytest

from pigeon.core.model import Entry, Normalized, Race
from pigeon.storage import PostgresStorage, Storage
from tests.fakes import BrokenStorage, DownStorage, SpyStorage
from tests.ingest.test_normalize import T6_7_CASES
from tests.support import day26

Db = psycopg.Connection[tuple[object, ...]]

ARRIVAL: dict[str, Any] = {
    "type": "arrival",
    "timer_id": "T1",
    "seq": 1,
    "race_id": "R1",
    "ring": "UA-26-0001",
    "clock": "2026-06-01T07:12:30Z",
}
POWER_ON: dict[str, Any] = {
    "type": "power_on",
    "timer_id": "T1",
    "seq": 1,
    "clock": "2000-01-01T00:00:00Z",
}
RACE_R9: dict[str, Any] = {
    "type": "race",
    "race_id": "R9",
    "release_at": "2026-06-01T06:00:00Z",
    "entries": [{"ring": "X-1", "loft_id": "LA"}, {"ring": "X-2", "loft_id": "LA"}],
    "distances_m": {"LA": 100000},
}
TABLES = ("races", "race_entries", "race_distances", "timer_events", "ring_replacements")


def event(base: dict[str, Any], **changes: object) -> bytes:
    return json.dumps({**base, **changes}).encode()


def post(base: str, data: bytes, content_type: str | None = None) -> httpx.Response:
    headers = {"Content-Type": content_type} if content_type else {}
    return httpx.post(base + "/events", content=data, headers=headers)


def status_of(r: httpx.Response) -> str:
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/json"
    return str(r.json()["status"])


def count(db: Db, table: str) -> int:
    row = db.execute(f"SELECT count(*) FROM {table}".encode()).fetchone()
    assert row is not None
    return int(str(row[0]))


def conflicts(base: str) -> list[dict[str, str]]:
    r = httpx.get(base + "/api/v1/conflicts")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/json"
    result: list[dict[str, str]] = r.json()["conflicts"]
    return result


@pytest.fixture
def base(serve: Callable[[Storage], str], pg_storage: PostgresStorage) -> str:
    return serve(pg_storage)


def test_t7_1_arrival_is_stored(base: str, db: Db) -> None:
    r = post(base, event(ARRIVAL))
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"status": "accepted"}
    rows = db.execute(
        "SELECT timer_id, seq, type, race_id, ring, clock FROM timer_events"
    ).fetchall()
    assert rows == [("T1", 1, "arrival", "R1", "UA-26-0001", 1780297950000000)]


def test_t7_2_the_same_event_three_times(base: str, db: Db) -> None:
    data = event(ARRIVAL)
    assert [status_of(post(base, data)) for _ in range(3)] == ["accepted", "duplicate", "duplicate"]
    assert count(db, "timer_events") == 1


def test_t7_3_same_content_other_spelling_is_a_duplicate(base: str, db: Db) -> None:
    assert status_of(post(base, event(ARRIVAL))) == "accepted"
    spelled = (
        b'{ "clock" : "2026-06-01T07:12:30+00:00",\n "ring":"UA-26-0001", "race_id":"R1",'
        b' "seq":1.0, "timer_id":"T1", "type":"arrival", "extra": [1, 2] }'
    )
    assert status_of(post(base, spelled)) == "duplicate"
    assert count(db, "event_conflicts") == 0


def test_t7_4_first_event_stands_conflict_is_recorded_once(base: str, db: Db) -> None:
    assert status_of(post(base, event(ARRIVAL, race_id="R1"))) == "accepted"
    other = event(POWER_ON)
    assert status_of(post(base, other)) == "conflict"
    assert db.execute("SELECT type FROM timer_events").fetchall() == [("arrival",)]
    rows = db.execute("SELECT kind, key_text, raw FROM event_conflicts").fetchall()
    assert rows == [("timer_event", "T1#1", other.decode())]
    listed = conflicts(base)
    assert [(c["kind"], c["key"], c["raw"]) for c in listed] == [
        ("timer_event", "T1#1", other.decode())
    ]
    assert listed[0]["received_at"].endswith("Z")
    for _ in range(3):
        assert status_of(post(base, other)) == "conflict"
    assert count(db, "event_conflicts") == 1
    assert len(conflicts(base)) == 1


def test_t7_5_race_first_one_stands(base: str, db: Db) -> None:
    assert status_of(post(base, event(RACE_R9))) == "accepted"
    later = event(RACE_R9, release_at="2026-06-01T05:00:00Z")
    assert status_of(post(base, later)) == "conflict"
    assert db.execute("SELECT release_at FROM races").fetchall() == [(day26("06:00:00"),)]
    reordered = event(RACE_R9, entries=list(reversed(RACE_R9["entries"])))
    assert status_of(post(base, reordered)) == "conflict"
    assert db.execute("SELECT position, ring FROM race_entries ORDER BY position").fetchall() == [
        (0, "X-1"),
        (1, "X-2"),
    ]
    assert [c["kind"] for c in conflicts(base)] == ["race", "race"]
    assert [c["key"] for c in conflicts(base)] == ["R9", "R9"]


def test_t7_6_ring_replacement(base: str, db: Db) -> None:
    ab = b'{"type":"ring_replaced","old_ring":"A","new_ring":"B"}'
    ba = b'{"type":"ring_replaced","old_ring":"B","new_ring":"A"}'
    assert [status_of(post(base, d)) for d in (ab, ab, ba)] == ["accepted", "duplicate", "accepted"]
    assert count(db, "ring_replacements") == 2


def test_t7_7_arrival_for_unknown_race_and_ring(base: str, db: Db) -> None:
    data = event(ARRIVAL, race_id="NO-SUCH-RACE", ring="NO-SUCH-RING")
    assert status_of(post(base, data)) == "accepted"
    assert count(db, "timer_events") == 1


@pytest.mark.parametrize("content_type", [None, "text/plain"])
def test_t7_8_any_content_type(base: str, content_type: str | None) -> None:
    assert status_of(post(base, event(ARRIVAL), content_type)) == "accepted"


def test_t7_9_invalid_bodies_are_refused_and_nothing_is_stored(base: str, db: Db) -> None:
    for data, reason in T6_7_CASES:
        r = post(base, data)
        assert r.status_code == 400, (data[:80], r.text)
        assert r.headers["content-type"] == "application/json"
        assert r.json() == {"status": "invalid", "reason": reason}, data[:80]
    for table in (*TABLES, "event_conflicts"):
        assert count(db, table) == 0, table


def test_t7_10_concurrent_repeats_are_stored_once(base: str, db: Db) -> None:
    def send(data: bytes) -> str:
        return status_of(post(base, data))

    with ThreadPoolExecutor(20) as pool:
        for seq in range(1, 11):
            data = event(ARRIVAL, seq=seq)
            results = list(pool.map(send, [data] * 20))
            assert sorted(results) == ["accepted"] + ["duplicate"] * 19, (seq, results)
            row = db.execute(
                "SELECT count(*) FROM timer_events WHERE seq = %s", (seq,)
            ).fetchone()
            assert row == (1,)


def test_t7_11_concurrent_events_with_one_key(base: str, db: Db) -> None:
    datas = [
        event(ARRIVAL, timer_id="T5", seq=1, clock=f"2026-06-01T07:12:3{n}Z") for n in range(10)
    ]
    with ThreadPoolExecutor(10) as pool:
        results = list(pool.map(lambda d: status_of(post(base, d)), datas))
    assert sorted(results) == ["accepted"] + ["conflict"] * 9
    assert count(db, "timer_events") == 1
    assert count(db, "event_conflicts") == 9


def test_t7_12_keys_are_compared_exactly(base: str, db: Db) -> None:
    for timer_id in ("T1", "t1", "T1 "):
        assert status_of(post(base, event(ARRIVAL, timer_id=timer_id))) == "accepted"
    assert count(db, "timer_events") == 3


def test_t7_13_seq_is_not_a_float(base: str, db: Db) -> None:
    for seq in ("9007199254740992", "9007199254740993"):
        data = f'{{"type":"power_on","timer_id":"T1","seq":{seq}}}'.encode()
        assert status_of(post(base, data)) == "accepted"
    rows = db.execute("SELECT seq FROM timer_events ORDER BY seq").fetchall()
    assert rows == [(9007199254740992,), (9007199254740993,)]


def test_t7_14_extreme_moments(base: str, db: Db) -> None:
    data = event(
        {"type": "clock_check", "timer_id": "T1", "seq": 1},
        clock="0001-01-01T00:00:00Z",
        true_time="9999-12-31T23:59:59.999999Z",
    )
    assert status_of(post(base, data)) == "accepted"
    row = db.execute("SELECT clock, true_time FROM timer_events").fetchone()
    assert row == (-62135596800000000, 253402300799999999)


def test_t7_15_the_unique_key_is_in_the_database(base: str, db: Db) -> None:
    assert status_of(post(base, event(ARRIVAL))) == "accepted"
    with pytest.raises(psycopg.errors.UniqueViolation):
        db.execute(
            "INSERT INTO timer_events (timer_id, seq, type, clock, raw)"
            " VALUES ('T1', 1, 'power_on', NULL, '{}')"
        )


def test_t7_16_raw_is_the_body_byte_for_byte(base: str, db: Db) -> None:
    data = (
        '{ "seq": 7,\n "type":"power_on", "note":"жу\\u0436", "timer_id" : "T9",'
        ' "seq": 7 }'
    ).encode()
    assert status_of(post(base, data)) == "accepted"
    row = db.execute("SELECT raw FROM timer_events").fetchone()
    assert row is not None
    assert str(row[0]).encode() == data


def test_t7_17_unavailable_and_broken_storage(serve: Callable[[Storage], str]) -> None:
    r = post(serve(DownStorage()), event(ARRIVAL))
    assert r.status_code == 503
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"status": "unavailable"}
    r = post(serve(BrokenStorage()), event(ARRIVAL))
    assert r.status_code == 500
    assert r.json() == {"status": "error"}


def test_t7_18_warnings(base: str, db: Db) -> None:
    data = event({k: v for k, v in ARRIVAL.items() if k != "ring"})
    r = post(base, data)
    assert r.status_code == 200
    assert r.json() == {"status": "accepted", "warnings": ["arrival_without_ring"]}
    assert db.execute("SELECT ring FROM timer_events").fetchall() == [(None,)]
    assert status_of(post(base, data)) == "duplicate"  # no warnings on a repeat


RACE_RD = (
    b'{"type":"race","race_id":"RD","release_at":"2026-06-01T06:00:00Z",'
    b'"entries":[{"ring":"X-1","loft_id":"LA"}],'
    b'"distances_m":{"LA":467263.0263022822,"LB":100000.1234567,"LC":1e5,"LD":1e400}}'
)


def test_t7_19_metres_are_kept_as_written(base: str, db: Db) -> None:
    assert status_of(post(base, RACE_RD)) == "accepted"
    expected = [
        ("LA", "467263.0263022822"),
        ("LB", "100000.1234567"),
        ("LC", "1e5"),
        ("LD", "1e400"),
    ]

    def stored() -> list[tuple[object, ...]]:
        return db.execute("SELECT loft_id, meters FROM race_distances ORDER BY loft_id").fetchall()

    assert stored() == expected
    assert status_of(post(base, RACE_RD)) == "duplicate"
    assert status_of(post(base, RACE_RD.replace(b'"LC":1e5', b'"LC":100000.0'))) == "duplicate"
    other = RACE_RD.replace(b"100000.1234567", b"100000.123457")
    assert status_of(post(base, other)) == "conflict"
    assert stored() == expected


@pytest.mark.timeout(30)
def test_t7_21_a_huge_distance_is_refused_and_the_app_stays_alive(base: str, db: Db) -> None:
    """The event of review defect 1: 12 entries and a distance of a million digits."""
    huge = b"1." + b"7" * 1_000_000
    data = (
        b'{"type":"race","race_id":"BIG","release_at":"2026-06-01T06:00:00Z","entries":['
        + b",".join(b'{"ring":"B-%d","loft_id":"L"}' % n for n in range(12))
        + b'],"distances_m":{"L":'
        + huge
        + b"}}"
    )
    assert 1_000_000 < len(data) < 1_048_576
    start = time.perf_counter()
    r = post(base, data)
    assert r.status_code == 400
    assert r.json() == {"status": "invalid", "reason": "invalid_field:distances_m"}
    assert time.perf_counter() - start < 5
    for table in (*TABLES, "event_conflicts"):
        assert count(db, table) == 0, table
    assert httpx.get(base + "/healthz").status_code == 200


MAX_BODY = 1_048_576
CHECK_EVENT = b'{"type":"ring_replaced","old_ring":"CHK-A","new_ring":"CHK-B"}'
TOO_LARGE = '{"status":"invalid","reason":"body_too_large"}'


def padded(size: int) -> bytes:
    return CHECK_EVENT + b" " * (size - len(CHECK_EVENT))


def chunks(data: bytes) -> Iterator[bytes]:
    for start in range(0, len(data), 65_536):
        yield data[start : start + 65_536]


def test_t7_22_the_body_is_at_most_1_048_576_bytes(
    base: str, db: Db, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO", logger="pigeon")
    r = post(base, padded(MAX_BODY + 1))
    assert (r.status_code, r.text) == (413, TOO_LARGE)
    assert r.headers["content-type"] == "application/json"
    # the same body without Content-Length: sent in chunks
    r = httpx.post(base + "/events", content=chunks(padded(MAX_BODY + 1)))
    assert (r.status_code, r.text) == (413, TOO_LARGE)
    lines = [m.getMessage() for m in caplog.records if m.levelname == "WARNING"]
    assert lines.count("event_invalid status=413 reason=body_too_large") == 2
    for table in (*TABLES, "event_conflicts"):
        assert count(db, table) == 0, table
    assert status_of(post(base, padded(MAX_BODY))) == "accepted"  # exactly at the limit
    assert status_of(post(base, CHECK_EVENT)) == "duplicate"
    # a chunked body at the limit is read whole as well
    r = httpx.post(base + "/events", content=chunks(padded(MAX_BODY)))
    assert status_of(r) == "duplicate"


def test_t7_22_a_body_over_the_limit_is_not_stored(serve: Callable[[Storage], str]) -> None:
    spy = SpyStorage()
    url = serve(spy) + "/events"
    assert httpx.post(url, content=padded(MAX_BODY + 1)).status_code == 413
    assert httpx.post(url, content=chunks(padded(MAX_BODY + 1))).status_code == 413
    assert spy.calls == []


def test_conflict_is_logged(base: str, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO", logger="pigeon")
    post(base, event(ARRIVAL))
    post(base, event(POWER_ON))
    post(base, b"{")
    post(base, event({k: v for k, v in ARRIVAL.items() if k != "ring"}, seq=2))
    lines = [r.getMessage() for r in caplog.records]
    assert "event_conflict status=200 kind=timer_event key=T1#1" in lines
    assert "event_invalid status=400 reason=invalid_json" in lines
    assert "event_warning status=200 code=arrival_without_ring" in lines


def test_a_race_is_stored_in_one_transaction(base: str, db: Db) -> None:
    """The race, its entries and its distances: all or nothing (here: all)."""
    assert status_of(post(base, event(RACE_R9))) == "accepted"
    assert count(db, "races") == 1
    assert count(db, "race_entries") == 2
    assert count(db, "race_distances") == 1


def test_a_large_body_is_accepted(base: str) -> None:
    entries = [{"ring": f"R-{n}", "loft_id": "L1"} for n in range(20000)]  # about 0.5 MB
    data = event(RACE_R9, entries=entries)
    assert len(data) > 400_000
    assert status_of(post(base, data)) == "accepted"


def test_concurrent_identical_races_are_stored_once(base: str, db: Db) -> None:
    data = event(RACE_R9)
    barrier = threading.Barrier(8)

    def send(_: int) -> str:
        barrier.wait()
        return status_of(post(base, data))

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(send, range(8)))
    assert sorted(results) == ["accepted"] + ["duplicate"] * 7
    assert count(db, "race_entries") == 2


def test_t7_x_conflicts_start_empty(base: str) -> None:
    assert conflicts(base) == []




def test_a_failed_race_leaves_nothing_behind(pg_storage: PostgresStorage, db: Db) -> None:
    """All or nothing: the CHECK on `meters` refuses the text, so the race row is rolled back."""
    bad = Race("RB", 5, (Entry("X-1", "LA"),), {"LA": "100000", "LB": "not a number"})
    with pytest.raises(psycopg.errors.CheckViolation):
        pg_storage.append(Normalized(bad, "{}"))
    for table in ("races", "race_entries", "race_distances", "event_conflicts"):
        assert count(db, table) == 0, table
