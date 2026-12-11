"""Step 11: the season of the simulator through the real application and the real test-db.

T11.6, T11.7, T11.11, T11.12, T11.13. The expected arrays are literals of the plan (appendix B.3),
kept in `simulator/season.json`; the application does not compute them.
"""

import json
import random
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from pigeon.storage import PostgresStorage, Storage
from simulator.__main__ import main
from simulator.generator import generate
from simulator.sender import send_event
from tests.http.test_events import Db, conflicts, count
from tests.http.test_results import FA, speeds
from tests.http.test_scenario import EXPECTED as EXPECTED_FA

SEASON_FILE = Path(__file__).parents[2] / "simulator/season.json"
SEASON: dict[str, Any] = json.loads(SEASON_FILE.read_text())
EVENTS = generate(SEASON)

# plan, step 11, scenario T11.7: the answers after the main group alone (no late events)
MAIN_GROUP_ONLY = {
    "SIM-R1": [
        ("SIM-UA-26-0001", "1953.13"),
        ("SIM-UA-26-0003", "1333.33"),
        ("SIM-UA-26-0005", "1250.00"),
        ("SIM-UA-26-0004", "1000.00"),
    ],
    "SIM-R2": [
        ("SIM-UA-26-0003", "1500.00"),
        ("SIM-UA-26-0001", "1250.00"),
        ("SIM-UA-26-0004", "1200.00"),
    ],
    "SIM-R3": [
        ("SIM-UA-26-0103", "1500.00"),
        ("SIM-UA-26-0001", "1200.00"),
        ("SIM-UA-26-0105", "1000.00"),
    ],
    "SIM-R4": [
        ("SIM-UA-26-0103", "1500.00"),
        ("SIM-UA-26-0001", "1234.57"),
        ("SIM-UA-26-0105", "1175.78"),
        ("SIM-UA-26-0104", "1000.00"),
    ],
}
FULL_SEASON = {
    race: [(r["ring"], str(r["speed_m_per_min"])) for r in rows]
    for race, rows in SEASON["expected_results"].items()
}


@pytest.fixture
def base(serve: Callable[[Storage], str], pg_storage: PostgresStorage) -> str:
    return serve(pg_storage)


def send_all(base: str, events: list[dict[str, Any]]) -> list[str]:
    statuses = []
    for event in events:
        outcome = send_event(base, event, 0)
        assert not outcome.rejected, event
        statuses.append(outcome.status)
    return statuses


def read_numbers(base: str, race_id: str) -> list[tuple[str, Decimal]]:
    return [(ring, Decimal(s)) for ring, s in speeds(base, race_id)]


def numbers(rows: list[tuple[str, str]]) -> list[tuple[str, Decimal]]:
    return [(ring, Decimal(s)) for ring, s in rows]


def test_t11_6_the_season_gives_the_expected_results(base: str) -> None:
    statuses = send_all(base, [e for e, _ in EVENTS])
    assert statuses == ["accepted"] * 41
    for race_id, rows in FULL_SEASON.items():
        assert read_numbers(base, race_id) == numbers(rows), race_id


def test_t11_7_the_late_group_changes_the_results(base: str) -> None:
    send_all(base, [e for e, late in EVENTS if not late])
    for race_id, rows in MAIN_GROUP_ONLY.items():
        assert read_numbers(base, race_id) == numbers(rows), race_id
    send_all(base, [e for e, late in EVENTS if late])
    for race_id, rows in FULL_SEASON.items():
        assert read_numbers(base, race_id) == numbers(rows), race_id


def test_the_three_exceptions_are_the_documented_assumptions(base: str) -> None:
    send_all(base, [e for e, _ in EVENTS])
    r2 = dict(read_numbers(base, "SIM-R2"))
    assert "SIM-UA-26-0005" not in r2  # A-8: the replacement was not sent
    assert "SIM-UA-26-0006" not in r2  # A-2: the time cannot be confirmed
    assert r2["SIM-UA-26-0007"] == Decimal("720.00")  # A-3, not the true 1125.00


def run_once(base: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = main(["once"], {"SIM_TARGET_URL": base, "SIM_INTERVAL_MS": "0"})
    return code, capsys.readouterr().out


def test_t11_11_verify_can_fail_and_once_makes_it_pass(
    base: str, capsys: pytest.CaptureFixture[str]
) -> None:
    env = {"SIM_TARGET_URL": base}
    assert main(["verify"], env) == 1
    assert "SIM CHECK FAIL race=SIM-R1" in capsys.readouterr().out
    code, out = run_once(base, capsys)
    assert code == 0
    assert out.strip().splitlines()[-1] == "SIM CHECK PASS races=4"
    assert main(["verify"], env) == 0
    assert capsys.readouterr().out.strip() == "SIM CHECK PASS races=4"


def test_t11_12_a_second_run_changes_nothing(
    base: str, db: Db, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_once(base, capsys)[0] == 0
    tables = ("races", "timer_events", "ring_replacements", "event_conflicts")
    before = {t: count(db, t) for t in tables}
    assert before == {"races": 4, "timer_events": 35, "ring_replacements": 2, "event_conflicts": 0}
    code, out = run_once(base, capsys)
    assert code == 0
    assert "accepted=0" in out and "conflict=0" in out
    assert {t: count(db, t) for t in tables} == before
    assert conflicts(base) == []


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_t11_13_the_season_and_the_fixture_fa_side_by_side(base: str, seed: int) -> None:
    rng = random.Random(seed)
    events = [*FA, *(e for e, _ in EVENTS)]
    events += [e for e in events if rng.random() < 0.2]
    rng.shuffle(events)
    send_all(base, events)
    for race_id, rows in EXPECTED_FA.items():
        assert read_numbers(base, race_id) == rows, race_id
    for race_id, season_rows in FULL_SEASON.items():
        assert read_numbers(base, race_id) == numbers(season_rows), race_id
    assert httpx.get(base + "/healthz").status_code == 200
