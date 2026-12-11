"""Step 10: data survive `down` and `up`. Run only by `scripts/check-persistence.sh`.

Both groups talk to the running `app` at APP_URL (not to a test server of this process).
`persist_write` sends events and reads the result; `persist_read` only reads, so it cannot
pass unless the data survived. Identifiers start with `CHK-` (plan A-20, step 10).
"""

import os

import httpx
import pytest

APP_URL = os.environ.get("APP_URL", "http://app:8080")
RACE = {
    "type": "race",
    "race_id": "CHK-R1",
    "release_at": "2026-06-01T06:00:00Z",
    "entries": [{"ring": "CHK-UA-1", "loft_id": "CHK-L1"}],
    "distances_m": {"CHK-L1": 100000},
}
ARRIVAL = {
    "type": "arrival",
    "timer_id": "CHK-T1",
    "seq": 1,
    "race_id": "CHK-R1",
    "ring": "CHK-UA-1",
    "clock": "2026-06-01T07:20:00Z",
}
# 100000 m * 60 / 4800 s = 1250.00 m/min
EXPECTED = '[{"ring":"CHK-UA-1","speed_m_per_min":1250.00}]'


def read_results() -> httpx.Response:
    return httpx.get(f"{APP_URL}/races/CHK-R1/results", timeout=10)


def assert_expected(r: httpx.Response) -> None:
    # the message prints the whole answer: pytest shortens long strings in its own diff
    got = f"{r.status_code} {r.text}"
    assert (r.status_code, r.text) == (200, EXPECTED), f"expected 200 {EXPECTED}, got {got}"


@pytest.mark.persist_write
def test_write_events_and_read_the_result() -> None:  # T10.1, first group
    for event in (RACE, ARRIVAL):
        r = httpx.post(f"{APP_URL}/events", json=event, timeout=10)
        # `duplicate` on a repeated run (T10.3): the data of the previous run are still there
        assert r.status_code == 200, r.text
        assert r.json()["status"] in ("accepted", "duplicate"), r.text
    r = read_results()
    assert_expected(r)


@pytest.mark.persist_read
def test_the_result_is_still_there() -> None:  # T10.1, second group: sends nothing
    r = read_results()
    assert_expected(r)
