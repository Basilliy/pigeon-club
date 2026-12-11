"""Step 9: the analyst's scenario (fixture F-A) end to end, over real HTTP and the real test-db.

The property: the same set of events gives the same answers in any order and with any repeats.
"""

import json
import os
import random
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import httpx
import pytest

from pigeon.storage import PostgresStorage, Storage, open_pool
from tests.http.test_results import FA, LATE_EVENT, speeds

Answers = dict[str, list[tuple[str, Decimal]]]

# `expected` of plan appendix A: ring and speed, in the order of the answer
EXPECTED: Answers = {
    race: [(ring, Decimal(speed)) for ring, speed in rows]
    for race, rows in {
        "R1": [
            ("UA-26-0009", "1953.13"),
            ("UA-26-0001", "1379.31"),
            ("UA-26-0003", "1333.33"),
            ("UA-26-0002", "1250.00"),
            ("UA-26-0007", "1250.00"),
            ("UA-26-0010", "1234.57"),
            ("UA-26-0004", "1000.00"),
            ("UA-26-0008", "1000.00"),
            ("UA-26-0006", "720.00"),
        ],
        "R2": [("UA-26-0020", "1000.00")],
        "R3": [("UA-26-0030", "720.00")],
    }.items()
}


def post_event(base: str, e: dict[str, object]) -> str:
    """Sends one event; any answer but 200 fails the test with the event and the body."""
    r = httpx.post(base + "/events", content=json.dumps(e).encode())
    assert r.status_code == 200, (e, r.status_code, r.text)
    return str(r.json()["status"])


def read_all(base: str) -> Answers:
    return {race: [(ring, Decimal(s)) for ring, s in speeds(base, race)] for race in EXPECTED}


def assert_expected(base: str, context: str) -> None:
    got = read_all(base)
    assert got == EXPECTED, f"{context}\nexpected {EXPECTED}\nactual   {got}"


def assert_counts(statuses: list[str], context: str) -> None:
    assert statuses.count("accepted") == len(FA), (context, statuses)
    assert statuses.count("duplicate") == len(statuses) - len(FA), (context, statuses)
    assert "conflict" not in statuses, context


@pytest.fixture
def base(serve: Callable[[Storage], str], pg_storage: PostgresStorage) -> str:
    return serve(pg_storage)


def test_t9_1_the_file_order(base: str) -> None:
    assert [post_event(base, e) for e in FA] == ["accepted"] * len(FA)
    assert_expected(base, "order of the file")


@pytest.mark.parametrize("seed", range(1, 21))
def test_t9_2_shuffled_with_repeats(base: str, seed: int) -> None:
    rng = random.Random(seed)
    events = list(FA) + [e for e in FA if rng.random() < 0.3]
    rng.shuffle(events)
    statuses = [post_event(base, e) for e in events]
    assert_counts(statuses, f"seed {seed}")
    assert_expected(base, f"seed {seed}")


def test_t9_3_eight_senders_at_once(base: str) -> None:
    events = [*FA, *FA]
    random.Random(93).shuffle(events)
    with ThreadPoolExecutor(8) as pool:
        statuses = list(pool.map(lambda e: post_event(base, e), events))
    assert_counts(statuses, "eight senders")  # the order of the answers is not checked
    assert_expected(base, "eight senders")


def test_t9_4_a_late_event_takes_a_result_away(base: str) -> None:
    for e in FA:
        post_event(base, e)
    assert post_event(base, json.loads(LATE_EVENT)) == "accepted"
    got = read_all(base)
    assert got["R2"] == []
    assert got["R1"] == EXPECTED["R1"] and got["R3"] == EXPECTED["R3"]


def test_t9_5_an_arrival_of_an_unknown_race_is_stored_but_gives_no_race(base: str) -> None:
    for e in FA:
        post_event(base, e)
    r = httpx.get(base + "/races/R0/results")
    assert (r.status_code, r.text) == (404, '{"error":"race_not_found"}')


def test_t9_6_the_state_lives_only_in_the_database(
    serve: Callable[[Storage], str], pg_storage: PostgresStorage
) -> None:
    url = os.environ["TEST_DATABASE_URL"]
    first_pool = open_pool(url)
    first = serve(PostgresStorage(first_pool))
    for e in FA:
        post_event(first, e)
    assert_expected(first, "before the restart")
    first_pool.close()  # the first process is gone: its connections are closed
    with pytest.raises(httpx.HTTPError):  # nothing answers from the dead pool's memory
        r = httpx.get(first + "/races/R1/results")
        r.raise_for_status()
    second_pool = open_pool(url)  # a new process: a new pool, an empty memory, the same database
    try:
        second = serve(PostgresStorage(second_pool))
        assert second != first
        assert_expected(second, "after the restart")
    finally:
        second_pool.close()
