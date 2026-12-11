"""Step 13: /api/v1/birds, /api/v1/races, /api/v1/races/{id} and the page (T13.4 ... T13.9)."""

import json
import re
from collections.abc import Callable
from datetime import datetime
from typing import Any
from urllib.parse import quote

import httpx
import pytest

from pigeon.storage import PostgresStorage, Storage
from tests.fakes import BrokenStorage, DownStorage
from tests.http.test_results import FA, results
from tests.simulator.test_season_through_app import EVENTS
from tests.support import SEASON_BIRDS

SEASON_EVENTS = [event for event, _late in EVENTS]
TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?Z")


@pytest.fixture
def base(serve: Callable[[Storage], str], pg_storage: PostgresStorage) -> str:
    return serve(pg_storage)


def send_all(base: str, events: list[dict[str, Any]]) -> None:
    for e in events:
        r = httpx.post(base + "/events", content=json.dumps(e).encode())
        assert r.status_code == 200 and r.json()["status"] == "accepted", (e, r.text)


def get(base: str, path: str) -> httpx.Response:
    r = httpx.get(base + path)
    assert r.headers["content-type"] == "application/json"
    return r


def api_race(base: str, race_id: str) -> httpx.Response:
    return get(base, f"/api/v1/races/{quote(race_id, safe='')}")


def test_t13_4_birds_after_the_season(base: str) -> None:
    send_all(base, SEASON_EVENTS)
    r = get(base, "/api/v1/birds")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"as_of", "birds"}
    assert TIME.fullmatch(body["as_of"])
    datetime.fromisoformat(body["as_of"])  # a time that R-4 parses
    got = [
        (
            b["rings"],
            b["starts"],
            b["finished"],
            b["not_recorded"],
            b["unconfirmed"],
            b["always_lost"],
            [(s["race_id"], s["status"]) for s in b["races"]],
        )
        for b in body["birds"]
    ]
    assert got == [tuple(b) for b in SEASON_BIRDS]
    seven = next(b for b in body["birds"] if b["rings"] == ["SIM-UA-26-0007"])
    assert [(s["race_id"], s["doubtful"]) for s in seven["races"]] == [
        ("SIM-R1", False),
        ("SIM-R2", True),
        ("SIM-R3", False),
        ("SIM-R4", False),
    ]
    assert seven["races"][1]["release_at"] == "2026-05-10T06:00:00Z"
    assert seven["races"][1]["ring"] == "SIM-UA-26-0007"


def test_t13_5_one_source_of_truth_for_the_protocol_and_the_page(base: str) -> None:
    send_all(base, [e for e in FA if e["type"] != "power_on" or e["seq"] != 3] + SEASON_EVENTS)
    race_ids = sorted({e["race_id"] for e in FA if e["type"] == "race"}) + [
        f"SIM-R{n}" for n in (1, 2, 3, 4)
    ]
    assert len(race_ids) == 7
    for race_id in race_ids:
        protocol = json.loads(results(base, race_id).text, parse_float=str)
        detail = json.loads(api_race(base, race_id).text, parse_float=str)
        finished = [
            {"ring": e["ring"], "speed_m_per_min": e["speed_m_per_min"]}
            for e in detail["entries"]
            if e["status"] == "finished"
        ]
        assert finished == protocol, race_id
        assert finished, race_id


def test_t13_6_details_of_a_race(base: str) -> None:
    send_all(base, SEASON_EVENTS)
    r = api_race(base, "SIM-R2")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"race_id", "release_at", "as_of", "entries", "anomalies"}
    assert body["race_id"] == "SIM-R2"
    assert body["release_at"] == "2026-05-10T06:00:00Z"
    assert TIME.fullmatch(body["as_of"])
    assert [(e["ring"], e["status"]) for e in body["entries"]] == [
        ("SIM-UA-26-0003", "finished"),
        ("SIM-UA-26-0001", "finished"),
        ("SIM-UA-26-0004", "finished"),
        ("SIM-UA-26-0007", "finished"),
        ("SIM-UA-26-0002", "no_arrival"),
        ("SIM-UA-26-0005", "no_arrival"),
        ("SIM-UA-26-0006", "clock_unknown"),
    ]
    seven = body["entries"][3]
    assert seven["doubtful"] is True
    assert seven["arrived_at"] == "2026-05-10T08:05:00Z"
    assert seven["clock_basis"] == "check_before"
    assert seven["flight_seconds"] == 7500
    assert seven["loft_id"] == "SIM-L3"
    assert set(seven) == {
        "ring",
        "loft_id",
        "status",
        "arrival_ring",
        "timer_id",
        "seq",
        "arrived_at",
        "clock_basis",
        "flight_seconds",
        "speed_m_per_min",
        "doubtful",
    }
    assert set(body["entries"][4]) == {"ring", "loft_id", "status"}
    assert body["anomalies"] == []
    four = next(e for e in api_race(base, "SIM-R3").json()["entries"] if e["ring"].endswith("0004"))
    assert four["arrival_ring"] == "SIM-UA-26-0104"


def test_flight_seconds_and_times_keep_a_fraction(base: str) -> None:
    send_all(
        base,
        [
            {
                "type": "race",
                "race_id": "F",
                "release_at": "2026-06-01T06:00:00Z",
                "entries": [{"ring": "F-1", "loft_id": "L"}],
                "distances_m": {"L": 60000},
            },
            {
                "type": "arrival",
                "timer_id": "TF",
                "seq": 1,
                "race_id": "F",
                "ring": "F-1",
                "clock": "2026-06-01T07:00:00.25Z",
            },
        ],
    )
    entry = api_race(base, "F").json()["entries"][0]
    assert (entry["arrived_at"], entry["flight_seconds"]) == ("2026-06-01T07:00:00.25Z", 3600.25)
    assert '"flight_seconds":3600.25' in api_race(base, "F").text


def test_anomalies_are_listed(base: str) -> None:
    send_all(
        base,
        [
            {
                "type": "race",
                "race_id": "D",
                "release_at": "2026-06-01T06:00:00Z",
                "entries": [{"ring": "D-1", "loft_id": "L"}, {"ring": "D-1", "loft_id": "L"}],
                "distances_m": {"L": 60000},
            },
        ],
    )
    assert api_race(base, "D").json()["anomalies"] == [
        {"kind": "duplicate_entry_ring", "ring": "D-1", "timer_id": None, "segment_start_seq": None}
    ]


def test_t13_7_negative_cases(base: str) -> None:
    r = api_race(base, "NOPE")
    assert (r.status_code, r.text) == (404, '{"error":"race_not_found"}')
    birds = get(base, "/api/v1/birds")
    assert birds.status_code == 200
    assert set(birds.json()) == {"as_of", "birds"} and birds.json()["birds"] == []
    assert get(base, "/api/v1/races").json() == {"races": []}


@pytest.mark.parametrize("path", ["/api/v1/birds", "/api/v1/races", "/api/v1/races/R1"])
def test_t13_7_storage_down_is_503_and_a_broken_storage_is_500(
    serve: Callable[[Storage], str], path: str
) -> None:
    down = httpx.get(serve(DownStorage()) + path)
    assert (down.status_code, down.text) == (503, '{"status":"unavailable"}')
    broken = httpx.get(serve(BrokenStorage()) + path)
    assert (broken.status_code, broken.text) == (500, '{"status":"error"}')


def test_t13_8_list_of_races(base: str) -> None:
    send_all(base, SEASON_EVENTS)
    r = get(base, "/api/v1/races")
    assert r.status_code == 200
    assert r.json() == {
        "races": [
            {
                "race_id": "SIM-R1",
                "release_at": "2026-05-03T06:00:00Z",
                "entries": 7,
                "finished": 6,
            },
            {
                "race_id": "SIM-R2",
                "release_at": "2026-05-10T06:00:00Z",
                "entries": 7,
                "finished": 4,
            },
            {
                "race_id": "SIM-R3",
                "release_at": "2026-05-17T06:00:00Z",
                "entries": 7,
                "finished": 6,
            },
            {
                "race_id": "SIM-R4",
                "release_at": "2026-05-24T06:00:00Z",
                "entries": 7,
                "finished": 6,
            },
        ]
    }


def sort_race(race_id: str, release_at: str) -> dict[str, Any]:
    return {
        "type": "race",
        "race_id": race_id,
        "release_at": release_at,
        "entries": [{"ring": f"{race_id}-1", "loft_id": "L"}],
        "distances_m": {"L": 60000},
    }


def test_t13_11_races_are_ordered_by_the_moment_not_by_the_text(base: str) -> None:
    send_all(
        base,
        [
            sort_race("SORT-A-later", "2031-01-01T06:00:00.5Z"),
            sort_race("SORT-B-earlier", "2031-01-01T06:00:00Z"),
            sort_race("SORT-0-same", "2031-01-01T06:00:00+00:00"),  # the same moment as B
        ],
    )
    ids = [line["race_id"] for line in get(base, "/api/v1/races").json()["races"]]
    assert ids == ["SORT-0-same", "SORT-B-earlier", "SORT-A-later"]  # equal moments: by race_id


def test_the_list_counts_entries_after_dropping_a_repeated_ring(base: str) -> None:
    send_all(
        base,
        [
            {
                "type": "race",
                "race_id": "D",
                "release_at": "2026-06-01T06:00:00Z",
                "entries": [{"ring": "D-1", "loft_id": "L"}, {"ring": "D-1", "loft_id": "L"}],
                "distances_m": {"L": 60000},
            },
        ],
    )
    assert get(base, "/api/v1/races").json()["races"][0]["entries"] == 1


def test_a_race_id_with_a_slash_in_the_details(base: str) -> None:
    send_all(
        base,
        [
            {
                "type": "race",
                "race_id": "A/B",
                "release_at": "2026-06-01T06:00:00Z",
                "entries": [{"ring": "S-1", "loft_id": "L"}],
                "distances_m": {"L": 60000},
            },
        ],
    )
    r = httpx.get(base + "/api/v1/races/A/B")
    assert r.status_code == 200 and r.json()["race_id"] == "A/B"


def test_t13_9_the_page(base: str) -> None:
    r = httpx.get(base + "/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    page = r.text
    for element in ("birds", "races", "race"):
        assert f'id="{element}"' in page
    assert "http://" not in page and "https://" not in page
    # the texts the plan asks for (F-5, F-14, SIM- prefix, three states, lower bound)
    for text in (
        "станом на",
        "запізнілі події можуть змінити таблицю",
        "дані з префіксом SIM- надсилає симулятор",
        "захід не зафіксовано",
        "не можемо підтвердити",
        "щоразу губиться",
        "швидкість — нижня межа",
        "помилка:",
        "Кільце ",
        "діє перший запис",
        "звірки годинника дають різні зсуви",
        "припущення A-1",
    ):
        assert text in page, text
    for path in ("/api/v1/birds", "/api/v1/races"):
        assert path in page


def test_the_page_is_not_served_for_other_methods_or_paths(base: str) -> None:
    assert httpx.post(base + "/", content=b"").status_code == 405
    assert httpx.get(base + "/index.html").status_code == 404
