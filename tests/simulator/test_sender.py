"""Step 11: sending with retries, the self-check and the modes (T11.9, T11.10, T11.11 on a fake)."""

import json
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

import simulator.__main__ as sim_main
from simulator.__main__ import main
from simulator.generator import cycle_plan, generate
from simulator.sender import self_check, send_event
from tests.fakes import ScriptedServer

SEASON_FILE = Path(__file__).parents[2] / "simulator/season.json"
SEASON: dict[str, Any] = json.loads(SEASON_FILE.read_text())
EVENT: dict[str, Any] = {"type": "ring_replaced", "old_ring": "SIM-A", "new_ring": "SIM-B"}
OK = (200, b'{"status":"accepted"}')


def expected_body(race_id: str) -> bytes:
    rows = SEASON["expected_results"][race_id]
    return json.dumps(rows).encode()


def fake_app(
    reject_nth_post: int | None = None, results: Callable[[str], bytes] = expected_body
) -> Callable[[str, str, bytes, int], tuple[int, bytes] | None]:
    """An application that accepts every event and answers with the expected results."""
    posts = 0

    def script(method: str, path: str, body: bytes, n: int) -> tuple[int, bytes] | None:
        nonlocal posts
        if method == "GET" and path == "/healthz":
            return 200, b'{"status":"ok"}'
        if method == "GET":
            return 200, results(path.split("/")[2])
        posts += 1
        if posts == reject_nth_post:
            return 400, b'{"status":"invalid","reason":"invalid_json"}'
        return OK

    return script


def test_t11_9_a_503_a_dropped_connection_then_200(capsys: pytest.CaptureFixture[str]) -> None:
    answers: list[tuple[int, bytes] | None] = [(503, b'{"status":"unavailable"}'), None, OK]
    with ScriptedServer(lambda m, p, b, n: answers[n - 1]) as server:
        outcome = send_event(server.url, EVENT, 0)
        assert [r[0] for r in server.requests] == ["POST"] * 3
        assert {r[2] for r in server.requests} == {json.dumps(EVENT).encode()}
    assert (outcome.rejected, outcome.status, outcome.attempts) == (False, "accepted", 3)
    assert capsys.readouterr().out.count("SIM RETRY") == 1  # the first failure only


def test_the_retry_line_comes_every_ten_attempts(capsys: pytest.CaptureFixture[str]) -> None:
    with ScriptedServer(lambda m, p, b, n: (503, b"{}") if n < 22 else OK) as server:
        outcome = send_event(server.url, EVENT, 0)
    assert outcome.attempts == 22
    assert capsys.readouterr().out.count("SIM RETRY") == 3  # attempts 1, 11, 21


def test_a_server_that_is_not_there_is_retried_until_it_appears(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with ScriptedServer(lambda m, p, b, n: OK) as server:
        url = server.url
    # the port is closed now: connection refused
    box: list[Any] = []
    thread = threading.Thread(target=lambda: box.append(send_event(url, EVENT, 0.01)))
    thread.start()
    thread.join(0.3)
    assert thread.is_alive()  # still retrying, not failed
    assert "SIM RETRY" in capsys.readouterr().out
    # the process stays up; end the test thread by bringing a server up on the same port
    port = int(url.rsplit(":", 1)[1])
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Length", "21")
            self.end_headers()
            self.wfile.write(b'{"status":"accepted"}\n')

        def log_message(self, format: str, *args: object) -> None:
            pass

    httpd = HTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    thread.join(5)
    httpd.shutdown()
    httpd.server_close()
    assert not thread.is_alive()
    assert box[0].status == "accepted"


def test_a_400_is_not_repeated(capsys: pytest.CaptureFixture[str]) -> None:
    with ScriptedServer(lambda m, p, b, n: (400, b'{"status":"invalid"}')) as server:
        outcome = send_event(server.url, EVENT, 0)
        assert len(server.requests) == 1
    assert outcome.rejected and outcome.code == 400 and outcome.attempts == 1
    assert capsys.readouterr().out.startswith("SIM REJECTED status=400 event=")


def test_a_conflict_answer_is_reported(capsys: pytest.CaptureFixture[str]) -> None:
    with ScriptedServer(lambda m, p, b, n: (200, b'{"status":"conflict"}')) as server:
        outcome = send_event(server.url, EVENT, 0)
    assert (outcome.rejected, outcome.status) == (False, "conflict")
    out = capsys.readouterr().out
    assert out.startswith("SIM CONFLICT event=") and "docker compose down -v" in out


# --- the self-check ---------------------------------------------------------------------------

EXPECTED_ONE = {
    "R": [{"ring": "A", "speed_m_per_min": 1250.0}, {"ring": "B", "speed_m_per_min": 1.5}]
}


def check_against(body: bytes, status: int = 200) -> bool:
    with ScriptedServer(lambda m, p, b, n: (status, body)) as server:
        return self_check(server.url, EXPECTED_ONE)


def test_the_self_check_compares_speeds_as_numbers(capsys: pytest.CaptureFixture[str]) -> None:
    body = b'[{"ring":"A","speed_m_per_min":1250.00},{"ring":"B","speed_m_per_min":1.50}]'
    assert check_against(body)
    assert capsys.readouterr().out.strip() == "SIM CHECK PASS races=1"


@pytest.mark.parametrize(
    "body",
    [
        b"[]",
        b'[{"ring":"B","speed_m_per_min":1.50},{"ring":"A","speed_m_per_min":1250.00}]',  # order
        b'[{"ring":"A","speed_m_per_min":1250.01},{"ring":"B","speed_m_per_min":1.50}]',  # speed
        b'[{"ring":"A","speed_m_per_min":1250.00}]',  # length
        b'[{"ring":"A","speed_m_per_min":1250.00},{"ring":"B","speed_m_per_min":1.50},'
        b'{"ring":"C","speed_m_per_min":1.00}]',
        b"not json",
    ],
)
def test_the_self_check_can_fail(body: bytes, capsys: pytest.CaptureFixture[str]) -> None:
    assert not check_against(body)
    out = capsys.readouterr().out
    assert out.startswith("SIM CHECK FAIL race=R expected=") and " actual=" in out
    assert "PASS" not in out


def test_the_self_check_fails_on_a_404_and_on_an_unreachable_app(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert not check_against(b'{"error":"race_not_found"}', 404)
    assert "SIM CHECK FAIL race=R" in capsys.readouterr().out
    with ScriptedServer(lambda m, p, b, n: OK) as server:
        url = server.url
    assert not self_check(url, EXPECTED_ONE)
    assert "SIM CHECK FAIL race=R" in capsys.readouterr().out


def test_the_race_id_is_quoted_in_the_check_url() -> None:
    with ScriptedServer(lambda m, p, b, n: (200, b"[]")) as server:
        self_check(server.url, {"a b/c": []})
        assert server.requests[0][1] == "/races/a%20b%2Fc/results"


# --- the modes ----------------------------------------------------------------------------------

SETTINGS = {"SIM_INTERVAL_MS": "0"}


def run_main(mode: str, url: str, **extra: str) -> int:
    return main([mode], {"SIM_TARGET_URL": url, **SETTINGS, **extra})


def test_once_sends_the_whole_plan_and_passes(capsys: pytest.CaptureFixture[str]) -> None:
    plan = cycle_plan(generate(SEASON), 1 + 1)  # SIM_SEED 1 and the cycle 1: seed 1 + 1
    with ScriptedServer(fake_app()) as server:
        code = run_main("once", server.url)
        posts = [json.loads(b) for m, _, b in server.requests if m == "POST"]
    out = capsys.readouterr().out.strip().splitlines()
    assert code == 0 and out[-1] == "SIM CHECK PASS races=4"
    assert posts == plan


def test_t11_10_a_rejected_event_is_sent_once_and_fails_the_cycle(
    capsys: pytest.CaptureFixture[str],
) -> None:
    plan = cycle_plan(generate(SEASON), 2)
    rejected = plan[4]
    with ScriptedServer(fake_app(reject_nth_post=5)) as server:
        code = run_main("once", server.url)
        sent = [b for m, _, b in server.requests if m == "POST"]
    out = capsys.readouterr().out
    assert code == 1
    assert out.count("SIM REJECTED status=400") == 1
    assert sent.count(json.dumps(rejected).encode()) == plan.count(rejected)
    assert len(sent) == len(plan)  # the cycle went on after the rejected event
    assert "SIM CHECK PASS races=4" in out  # the answers are right: only the rejection fails it


def test_verify_sends_nothing() -> None:
    with ScriptedServer(fake_app()) as server:
        assert run_main("verify", server.url) == 0
        assert all(m == "GET" for m, _, _ in server.requests)
        assert len(server.requests) == 4


def test_verify_fails_on_a_wrong_answer(capsys: pytest.CaptureFixture[str]) -> None:
    with ScriptedServer(fake_app(results=lambda race: b"[]")) as server:
        assert run_main("verify", server.url) == 1
    assert "SIM CHECK FAIL race=SIM-R1" in capsys.readouterr().out


def test_a_broken_season_stops_before_the_first_request(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    season = json.loads(json.dumps(SEASON))
    timeline = season["timers"][1]["timeline"]
    timeline[0], timeline[1] = timeline[1], timeline[0]
    bad = tmp_path / "season.json"
    bad.write_text(json.dumps(season))
    with ScriptedServer(fake_app()) as server:
        code = main(["once"], {"SIM_TARGET_URL": server.url, **SETTINGS}, bad)
        assert server.requests == []
    assert code != 0
    assert "timeline_not_sorted" in capsys.readouterr().out
    bad.write_text("{not json")
    assert main(["once"], {"SIM_TARGET_URL": "http://127.0.0.1:9"}, bad) != 0


@pytest.mark.parametrize(
    "argv, env",
    [
        ([], {}),
        (["fly"], {}),
        (["once", "extra"], {}),
        (["once"], {"SIM_SEED": "x"}),
        (["once"], {"SIM_INTERVAL_MS": "-1"}),
        (["once"], {"SIM_PAUSE_S": "soon"}),
    ],
)
def test_wrong_arguments_and_settings_are_a_loud_failure(
    argv: list[str], env: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(argv, {"SIM_TARGET_URL": "http://127.0.0.1:9", **env}) == 2
    assert "SIM ERROR" in capsys.readouterr().out


class Stop(Exception):
    pass


def test_run_waits_for_health_then_cycles_forever(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sim_main, "RETRY_PAUSE_S", 0)
    pauses: list[float] = []

    def pause(seconds: float) -> None:
        pauses.append(seconds)
        if len(pauses) == 2:
            raise Stop

    monkeypatch.setattr(sim_main, "_pause", pause)
    health = 0

    def script(method: str, path: str, body: bytes, n: int) -> tuple[int, bytes] | None:
        nonlocal health
        if path == "/healthz":
            health += 1
            return (503, b"{}") if health < 3 else (200, b'{"status":"ok"}')
        return fake_app()(method, path, body, n)

    with ScriptedServer(script) as server, pytest.raises(Stop):
        run_main("run", server.url, SIM_PAUSE_S="7", SIM_SEED="5")
    assert health == 3
    assert pauses == [7.0, 7.0]  # two cycles, each followed by the pause
    out = capsys.readouterr().out
    assert out.count("SIM CHECK PASS races=4") == 2
    assert "SIM CYCLE n=1" in out and "SIM CYCLE n=2" in out
    assert "SIM RETRY" in out


def test_run_goes_on_after_a_failed_check(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pauses: list[float] = []

    def pause(seconds: float) -> None:
        pauses.append(seconds)
        if len(pauses) == 2:
            raise Stop

    monkeypatch.setattr(sim_main, "_pause", pause)
    with ScriptedServer(fake_app(results=lambda race: b"[]")) as server, pytest.raises(Stop):
        run_main("run", server.url)
    assert capsys.readouterr().out.count("SIM CHECK FAIL race=SIM-R1") == 2

