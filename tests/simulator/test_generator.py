"""Step 11: the generator of the simulator (T11.1 ... T11.5, T11.8, T11.14).

Expected clock values are literals of the plan (step 11, items 2 and 3); they are the clock values
of the examples P3 and P4 of the analysis. Nothing here uses the code of the application.
"""

import copy
import json
from pathlib import Path
from typing import Any

import pytest

import simulator.generator as generator
from simulator.generator import SeasonError, cycle_plan, generate

SEASON_PATH = Path(generator.__file__).with_name("season.json")


def load_season() -> dict[str, Any]:
    season: dict[str, Any] = json.loads(SEASON_PATH.read_text(encoding="utf-8"))
    return season


def of_timer(timer_id: str) -> dict[int, dict[str, Any]]:
    """The events of one timer by seq."""
    events = [e for e, _ in generate(load_season()) if e.get("timer_id") == timer_id]
    return {e["seq"]: e for e in events}


def test_t11_1_the_first_events_of_sim_t2() -> None:
    t2 = of_timer("SIM-T2")
    assert len(t2) == 12
    assert [(e["type"], e["seq"], e["clock"]) for e in (t2[i] for i in (1, 2, 3, 4))] == [
        ("power_on", 1, "2000-01-01T00:00:00Z"),
        ("arrival", 2, "2000-01-01T00:40:00Z"),
        ("clock_check", 3, "2000-01-01T01:00:00Z"),
        ("arrival", 4, "2000-01-01T01:10:00Z"),
    ]
    assert t2[3]["true_time"] == "2026-05-03T07:50:00Z"
    assert "true_time" not in t2[2]
    assert t2[2]["race_id"] == "SIM-R1" and t2[2]["ring"] == "SIM-UA-26-0003"


def test_t11_2_the_rest_of_sim_t2() -> None:
    t2 = of_timer("SIM-T2")
    assert {i: t2[i]["clock"] for i in range(5, 13)} == {
        5: "2000-01-08T00:46:00Z",
        6: "2000-01-08T01:10:00Z",  # the shift stays for a week
        7: "2030-01-01T00:00:00Z",
        8: "2030-01-01T00:05:00Z",
        9: "2030-01-01T02:45:00Z",
        10: "2030-01-01T03:05:00Z",
        11: "2030-01-08T02:25:00Z",
        12: "2030-01-08T03:05:00Z",
    }
    assert t2[7]["type"] == "power_on"
    assert t2[8]["type"] == "clock_check" and t2[8]["true_time"] == "2026-05-17T05:00:00Z"


def test_t11_3_sim_t3_and_sim_t1() -> None:
    t3 = of_timer("SIM-T3")
    assert {i: t3[i]["clock"] for i in (3, 4, 5, 6, 7, 8, 9, 12)} == {
        3: "2000-01-01T00:00:00Z",
        4: "2000-01-01T00:30:00Z",
        5: "2000-01-01T00:40:00Z",
        6: "2000-01-01T00:00:00Z",
        7: "2000-01-01T00:10:00Z",
        8: "2000-01-01T00:20:00Z",
        9: "2000-01-07T23:35:00Z",
        12: "2000-01-15T00:15:00Z",
    }
    assert (t3[3]["type"], t3[6]["type"], t3[7]["type"]) == ("power_on", "power_on", "clock_check")
    assert t3[7]["true_time"] == "2026-05-10T07:55:00Z"
    # before the first power_on the clock is the true time
    assert t3[1]["clock"] == "2026-05-03T07:15:00Z" and t3[2]["clock"] == "2026-05-03T07:30:00Z"
    t1 = of_timer("SIM-T1")
    timeline = next(t for t in load_season()["timers"] if t["timer_id"] == "SIM-T1")["timeline"]
    assert len(t1) == 11
    assert [t1[i + 1]["clock"] for i in range(11)] == [x["true"] for x in timeline]


def test_t11_4_a_timeline_out_of_order_is_an_error() -> None:
    season = load_season()
    timeline = season["timers"][0]["timeline"]
    timeline[0], timeline[1] = timeline[1], timeline[0]
    with pytest.raises(SeasonError, match="timeline_not_sorted"):
        generate(season)


def test_a_season_without_a_required_field_is_an_error() -> None:
    season = load_season()
    del season["timers"][0]["timeline"][0]["ring"]
    with pytest.raises(SeasonError, match="malformed_season"):
        generate(season)
    season = load_season()
    season["timers"][0]["timeline"][0]["kind"] = "teleport"
    with pytest.raises(SeasonError, match="unknown_kind"):
        generate(season)


def ids_of(event: dict[str, Any]) -> list[str]:
    """Every identifier an event carries: race_id, timer_id, rings, loft_id, keys of distances_m."""
    keys = ("race_id", "timer_id", "ring", "old_ring", "new_ring")
    found = [str(event[k]) for k in keys if k in event]
    found += [e["ring"] for e in event.get("entries", [])]
    found += [e["loft_id"] for e in event.get("entries", [])]
    found += list(event.get("distances_m", {}))
    return found


def test_t11_5_every_identifier_starts_with_sim() -> None:
    events = generate(load_season())
    assert len(events) == 41
    for event, _ in events:
        ids = ids_of(event)
        assert ids, event
        assert all(x.startswith("SIM-") for x in ids), event


def test_the_season_has_41_events_of_the_planned_kinds() -> None:
    events = generate(load_season())
    kinds = [e["type"] for e, _ in events]
    assert {k: kinds.count(k) for k in set(kinds)} == {
        "race": 4,
        "arrival": 28,
        "power_on": 4,
        "clock_check": 3,
        "ring_replaced": 2,
    }
    # the late group: the silent timer and the late replacement; the rest is the main group
    late = [e for e, is_late in events if is_late]
    assert len(late) == 13
    assert {e.get("timer_id") for e in late} == {"SIM-T3", None}
    assert [e["new_ring"] for e in late if e["type"] == "ring_replaced"] == ["SIM-UA-26-0104"]
    assert sum(1 for _, is_late in events if not is_late) == 28


def test_generate_does_not_change_its_input() -> None:
    season = load_season()
    before = copy.deepcopy(season)
    generate(season)
    assert season == before


def test_t11_8_the_plan_of_a_cycle() -> None:
    events = generate(load_season())
    everything = [json.dumps(e, sort_keys=True) for e, _ in events]
    late = {json.dumps(e, sort_keys=True) for e, is_late in events if is_late}
    plans = {}
    for seed in (1, 2, 3):
        plan = [json.dumps(e, sort_keys=True) for e in cycle_plan(events, seed)]
        plans[seed] = plan
        assert set(plan) == set(everything), seed
        # the late group stands after the main group
        first_late = min(i for i, e in enumerate(plan) if e in late)
        assert all(e in late for e in plan[first_late:]), seed
        # an extra event equals the one before it; there are not more than 41 + 41 events
        seen: set[str] = set()
        for i, e in enumerate(plan):
            if e in seen:
                assert plan[i - 1] == e, (seed, i)
            seen.add(e)
        assert 41 <= len(plan) < 82
    assert [json.dumps(e, sort_keys=True) for e in cycle_plan(events, 1)] == plans[1]
    assert plans[1] != plans[2]


def test_the_repeats_come_with_the_probability_of_the_plan() -> None:
    events = generate(load_season())
    extra = sum(len(cycle_plan(events, seed)) - 41 for seed in range(1, 101))
    assert 0.12 * 4100 < extra < 0.28 * 4100  # 0.2 of 41 events in 100 plans


def test_t11_14_expected_notes_name_three_exceptions() -> None:
    season = load_season()
    notes = season["expected_notes"]
    assert sorted(notes) == [
        "SIM-R2/SIM-UA-26-0005",
        "SIM-R2/SIM-UA-26-0006",
        "SIM-R2/SIM-UA-26-0007",
    ]
    races = {r["race_id"]: {e["ring"] for e in r["entries"]} for r in season["races"]}
    for key in notes:
        race_id, ring = key.split("/")
        assert ring in races[race_id], key
    # the simulator does not send the field
    sent = [e for e, _ in generate(season)]
    assert all("expected_notes" not in e and "expected_results" not in e for e in sent)
