"""Step 8: GET /races/{race_id}/results (T8.1 ... T8.12) on the real test-db, over real HTTP."""

import contextlib
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, cast
from urllib.parse import quote

import httpx
import pytest

from pigeon.storage import PostgresStorage, Storage
from tests.fakes import BrokenStorage, DownStorage, SpyStorage
from tests.http.test_events import RACE_R9, event, post, status_of

FA = [json.loads(line) for line in (Path(__file__).parents[1] / "fixtures/fa.jsonl").open()]


def fa(type_: str, **match: object) -> dict[str, Any]:
    """The one event of fixture F-A with this type and these fields."""
    found = [e for e in FA if e["type"] == type_ and all(e.get(k) == v for k, v in match.items())]
    assert len(found) == 1, (type_, match, found)
    one: dict[str, Any] = found[0]
    return one


def send(base: str, e: dict[str, Any]) -> None:
    assert status_of(post(base, json.dumps(e).encode())) == "accepted"


def results(base: str, race_id: str) -> httpx.Response:
    return httpx.get(f"{base}/races/{quote(race_id, safe='')}/results")


def speeds(base: str, race_id: str) -> list[tuple[str, str]]:
    """(ring, text of the speed) of every result, read from the raw text of the answer."""
    r = results(base, race_id)
    assert r.status_code == 200, r.text
    return re.findall(r'\{"ring":"([^"]+)","speed_m_per_min":([0-9.]+)\}', r.text)


@pytest.fixture
def base(serve: Callable[[Storage], str], pg_storage: PostgresStorage) -> str:
    return serve(pg_storage)


# the late power_on of plan appendix A: it cuts the segment between the arrival and the check
LATE_EVENT = '{"type": "power_on", "timer_id": "T7", "seq": 3, "clock": "2000-01-01T00:00:00Z"}'
R1_FIRST = '[{"ring":"UA-26-0001","speed_m_per_min":1379.31}]'
T1_ARRIVAL_1 = fa("arrival", timer_id="T1", seq=1)


def test_t8_1_one_arrival_one_result(base: str) -> None:
    send(base, fa("race", race_id="R1"))
    send(base, T1_ARRIVAL_1)
    r = results(base, "R1")
    assert (r.status_code, r.text) == (200, R1_FIRST)


def test_t8_2_unknown_race_is_404(base: str) -> None:
    r = results(base, "NOPE")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/json"
    assert r.text == '{"error":"race_not_found"}'


def test_t8_3_a_race_without_arrivals_is_an_empty_array(base: str) -> None:
    send(base, fa("race", race_id="R1"))
    r = results(base, "R1")
    assert (r.status_code, r.text) == (200, "[]")


def test_t8_4_the_order_of_events_does_not_matter(base: str) -> None:
    send(base, T1_ARRIVAL_1)
    assert results(base, "R1").status_code == 404  # the arrival alone does not make a race
    send(base, fa("race", race_id="R1"))
    r = results(base, "R1")
    assert (r.status_code, r.text) == (200, R1_FIRST)


def test_t8_5_a_result_appears_and_disappears_with_the_clock_events(base: str) -> None:
    send(base, fa("race", race_id="R2"))
    expected = '[{"ring":"UA-26-0020","speed_m_per_min":1000.00}]'
    steps = [
        (fa("arrival", timer_id="T7", seq=2), "[]"),
        (fa("clock_check", timer_id="T7", seq=4), expected),
        (fa("power_on", timer_id="T7", seq=1), expected),
        (json.loads(LATE_EVENT), "[]"),
    ]
    for e, answer in steps:
        send(base, e)
        r = results(base, "R2")
        assert (r.status_code, r.text) == (200, answer), e


@pytest.mark.parametrize("race_id", ["R 1", "Р-1"])
def test_t8_6_race_id_is_decoded_from_the_url(base: str, race_id: str) -> None:
    send(base, {**fa("race", race_id="R1"), "race_id": race_id})
    r = results(base, race_id)
    assert (r.status_code, r.text) == (200, "[]")
    assert "%" in str(r.request.url)  # the id went through the URL encoded


def test_t8_7_the_first_race_stands(base: str) -> None:
    assert status_of(post(base, event(RACE_R9))) == "accepted"
    other = event(RACE_R9, release_at="2026-06-01T05:00:00Z")
    assert status_of(post(base, other)) == "conflict"
    arrival = {
        "type": "arrival",
        "timer_id": "TA",
        "seq": 1,
        "race_id": "R9",
        "ring": "X-1",
        "clock": "2026-06-01T05:30:00Z",
    }
    send(base, arrival)
    r = results(base, "R9")
    # the first race (release 06:00:00) is in force: the arrival lies before the release
    assert (r.status_code, r.text) == (200, "[]")


def test_t8_8_format(base: str) -> None:
    send(base, fa("race", race_id="R1"))
    send(base, T1_ARRIVAL_1)
    r = results(base, "R1")
    assert r.headers["content-type"] == "application/json"
    assert re.fullmatch(r'\[\{"ring":"[^"]+","speed_m_per_min":[0-9]+\.[0-9]{2}\}\]', r.text)
    assert [set(item) for item in r.json()] == [{"ring", "speed_m_per_min"}]


def test_t8_9_down_and_broken_storage(serve: Callable[[Storage], str]) -> None:
    down = httpx.get(serve(DownStorage()) + "/races/R1/results")
    assert (down.status_code, down.text) == (503, '{"status":"unavailable"}')
    broken = httpx.get(serve(BrokenStorage()) + "/races/R1/results")
    assert (broken.status_code, broken.text) == (500, '{"status":"error"}')
    assert not down.text.startswith("[") and not broken.text.startswith("[")


def test_t8_10_only_the_clock_events_of_the_arrival_timers_are_read(base: str) -> None:
    send(base, fa("race", race_id="R2"))
    send(base, fa("arrival", timer_id="T7", seq=2))
    send(base, fa("clock_check", timer_id="T7", seq=4))
    send(base, {"type": "power_on", "timer_id": "T99", "seq": 1, "clock": "2000-01-01T00:00:00Z"})
    other_race_arrival = {
        "type": "arrival",
        "timer_id": "T7",
        "seq": 9,
        "race_id": "R1",
        "ring": "UA-26-0020",
        "clock": "2000-01-01T00:25:00Z",
    }
    send(base, other_race_arrival)
    r = results(base, "R2")
    assert (r.status_code, r.text) == (200, '[{"ring":"UA-26-0020","speed_m_per_min":1000.00}]')


def _meters_race(race_id: str, entries: list[tuple[str, str]], meters: dict[str, str]) -> bytes:
    """The body of a race with the metres written as given (no float passes through Python)."""
    ents = ",".join(f'{{"ring":"{r}","loft_id":"{ln}"}}' for r, ln in entries)
    dist = ",".join(f'"{ln}":{m}' for ln, m in meters.items())
    return (
        f'{{"type":"race","race_id":"{race_id}","release_at":"2026-06-01T06:00:00Z",'
        f'"entries":[{ents}],"distances_m":{{{dist}}}}}'
    ).encode()


def _arrival(race_id: str, seq: int, ring: str, hms: str) -> bytes:
    return json.dumps(
        {
            "type": "arrival",
            "timer_id": "TA",
            "seq": seq,
            "race_id": race_id,
            "ring": ring,
            "clock": f"2026-06-01T{hms}Z",
        }
    ).encode()


def test_t8_11_metres_with_many_digits_through_http(base: str) -> None:
    body = _meters_race(
        "RM",
        [("X-1", "LA"), ("X-2", "LB"), ("X-3", "LC")],
        {"LA": "100000.4999999", "LB": "467263.0263022822", "LC": "33333.333333333336"},
    )
    assert status_of(post(base, body)) == "accepted"
    for seq, ring, hms in [(1, "X-1", "07:40:00"), (2, "X-2", "12:00:00"), (3, "X-3", "07:20:00")]:
        assert status_of(post(base, _arrival("RM", seq, ring, hms))) == "accepted"
    expected = (
        '[{"ring":"X-2","speed_m_per_min":1297.95},{"ring":"X-1","speed_m_per_min":1000.00},'
        '{"ring":"X-3","speed_m_per_min":416.67}]'
    )
    assert results(base, "RM").text == expected
    assert status_of(post(base, body)) == "duplicate"
    assert results(base, "RM").text == expected


def test_t8_12_one_number_out_of_range_does_not_take_the_race_down(base: str) -> None:
    body = _meters_race("RN", [("X-1", "LA"), ("X-2", "LB")], {"LA": "100000", "LB": "1e400"})
    assert status_of(post(base, body)) == "accepted"
    assert status_of(post(base, _arrival("RN", 1, "X-1", "07:20:00"))) == "accepted"
    assert status_of(post(base, _arrival("RN", 2, "X-2", "07:20:00"))) == "accepted"
    r = results(base, "RN")
    assert (r.status_code, r.text) == (200, '[{"ring":"X-1","speed_m_per_min":1250.00}]')


def test_the_whole_fixture_fa_gives_the_expected_answers(base: str) -> None:
    for e in FA:
        send(base, e)
    assert speeds(base, "R1") == [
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
    assert speeds(base, "R2") == [("UA-26-0020", "1000.00")]
    assert speeds(base, "R3") == [("UA-26-0030", "720.00")]


def test_a_race_id_with_a_slash(base: str) -> None:
    send(base, {**fa("race", race_id="R1"), "race_id": "2026/6"})
    r = results(base, "2026/6")
    assert (r.status_code, r.text) == (200, "[]")


class _HookConn:
    """A connection that runs `hook` once, just before the first statement starting with `when`."""

    def __init__(self, inner: Any, when: str, hook: Callable[[], None]) -> None:
        self._inner, self._when, self._hook = inner, when, hook

    def execute(self, query: Any, *args: Any, **kwargs: Any) -> Any:
        if self._hook is not None and str(query).startswith(self._when):
            hook, self._hook = self._hook, None  # type: ignore[assignment]
            hook()
        return self._inner.execute(query, *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


class _HookPool:
    def __init__(self, pool: Any, when: str, hook: Callable[[], None]) -> None:
        self._pool, self._when, self._hook = pool, when, hook

    @contextlib.contextmanager
    def connection(self) -> Iterator[_HookConn]:
        with self._pool.connection() as conn:
            yield _HookConn(conn, self._when, self._hook)


def test_the_context_is_one_snapshot_and_the_connection_goes_back_clean(
    base: str, pg_storage: PostgresStorage
) -> None:
    """ADR-4: a write that commits in the middle of the read is not seen by the same read."""
    send(base, fa("race", race_id="R1"))

    def late_arrival() -> None:  # commits on another connection between two SELECTs
        send(base, T1_ARRIVAL_1)

    hooked = _HookPool(pg_storage._pool, "SELECT timer_id", late_arrival)
    storage = PostgresStorage(cast(Any, hooked))
    context = storage.load_race_context("R1")
    assert context is not None and context.timer_events == ()
    assert speeds(base, "R1") == [("UA-26-0001", "1379.31")]  # a new read sees it
    # the pool hands the same connection out again: it must write (not read only) at read committed
    with pg_storage._pool.connection() as conn:
        row = conn.execute("SHOW transaction_isolation").fetchone()
        assert row == ("read committed",)
    send(base, fa("arrival", timer_id="T1", seq=2))


IMPOSSIBLE_PATHS = ["/races/%00/results", "/api/v1/races/%00", "/races/" + "a" * 256 + "/results"]


def test_t8_14_a_race_id_that_cannot_exist_is_404_and_storage_is_not_called(
    serve: Callable[[Storage], str], pg_storage: PostgresStorage, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("ERROR", logger="pigeon")
    real = serve(pg_storage)
    for path in IMPOSSIBLE_PATHS:
        r = httpx.get(real + path)
        assert (r.status_code, r.text) == (404, '{"error":"race_not_found"}'), path
    assert caplog.records == []  # no stack trace in the log
    spy = SpyStorage()
    spied = serve(spy)
    for path in IMPOSSIBLE_PATHS:
        r = httpx.get(spied + path)
        assert (r.status_code, r.text) == (404, '{"error":"race_not_found"}'), path
    assert spy.calls == []
