"""Simulator of timers: modes `run`, `once`, `verify` (plan, step 11).

    python -m simulator run     # wait for the application, then cycles without end
    python -m simulator once    # one cycle and the self-check; exit code 0 only on PASS
    python -m simulator verify  # the self-check only
"""

import json
import os
import signal
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

from simulator.generator import Event, SeasonError, cycle_plan, generate
from simulator.sender import RETRY_LINE_EVERY, TIMEOUT_S, self_check, send_event

SEASON_PATH = Path(__file__).with_name("season.json")
RETRY_PAUSE_S = 1.0  # between attempts to send one event and between probes of /healthz
USAGE = "usage: python -m simulator run|once|verify"


@dataclass(frozen=True)
class Settings:
    target: str
    interval_s: float
    pause_s: float
    seed: int


class UsageError(Exception):
    pass


def _settings(environ: Mapping[str, str]) -> Settings:
    def number(name: str, default: str, kind: type[int] | type[float]) -> Any:
        text = environ.get(name, default)
        try:
            value = kind(text)
        except ValueError:
            raise UsageError(f"{name} must be a number, got {text!r}") from None
        if name != "SIM_SEED" and value < 0:
            raise UsageError(f"{name} must not be negative, got {text!r}")
        return value

    return Settings(
        target=environ.get("SIM_TARGET_URL", "http://app:8080"),
        interval_s=number("SIM_INTERVAL_MS", "100", int) / 1000,
        pause_s=number("SIM_PAUSE_S", "30", float),
        seed=number("SIM_SEED", "1", int),
    )


def _pause(seconds: float) -> None:
    time.sleep(seconds)


def _wait_for_app(target: str) -> None:
    """Waits for 200 from GET /healthz; prints SIM RETRY on the first failure, then once per 10."""
    attempts = 0
    while True:
        attempts += 1
        try:
            with urllib.request.urlopen(f"{target.rstrip('/')}/healthz", timeout=TIMEOUT_S) as r:
                if r.status == 200:
                    return
                reason = f"status={r.status}"
        except urllib.error.HTTPError as err:
            reason = f"status={err.code}"
            err.close()
        except (OSError, ValueError) as err:
            reason = type(err).__name__
        if attempts % RETRY_LINE_EVERY == 1:
            print(
                f"SIM RETRY attempt={attempts} reason={reason} waiting for {target}/healthz",
                flush=True,
            )
        time.sleep(RETRY_PAUSE_S)


def _cycle(n: int, plan: Sequence[Event], settings: Settings) -> bool:
    """Sends the plan. False if the application rejected (4xx) at least one event."""
    counts: Counter[str] = Counter()
    for i, event in enumerate(plan):
        if i and settings.interval_s:
            time.sleep(settings.interval_s)
        outcome = send_event(settings.target, event, RETRY_PAUSE_S)
        counts["rejected" if outcome.rejected else outcome.status or "ok"] += 1
    print(
        f"SIM CYCLE n={n} events={len(plan)} accepted={counts['accepted']} "
        f"duplicate={counts['duplicate']} conflict={counts['conflict']} "
        f"rejected={counts['rejected']}",
        flush=True,
    )
    return counts["rejected"] == 0


def _terminate(signum: int, frame: object) -> NoReturn:
    # PID 1 of a container ignores SIGTERM without a handler: `docker compose stop` would wait 10 s
    raise SystemExit(0)


def main(
    argv: Sequence[str],
    environ: Mapping[str, str] = os.environ,
    season_path: Path = SEASON_PATH,
) -> int:
    if len(argv) != 1 or argv[0] not in ("run", "once", "verify"):
        print(f"SIM ERROR {USAGE}", flush=True)
        return 2
    mode = argv[0]
    try:
        settings = _settings(environ)
        season: dict[str, Any] = json.loads(season_path.read_text(encoding="utf-8"))
        events = generate(season)  # a broken season stops here, before the first request
        expected = season["expected_results"]
    except UsageError as err:
        print(f"SIM ERROR settings: {err}", flush=True)
        return 2
    except (OSError, ValueError, KeyError, TypeError) as err:  # SeasonError is a ValueError
        kind = "season" if isinstance(err, SeasonError) else "season file"
        print(f"SIM ERROR {kind}: {err}", flush=True)
        return 2

    if mode == "verify":
        return 0 if self_check(settings.target, expected) else 1
    if mode == "once":
        sent = _cycle(1, cycle_plan(events, settings.seed + 1), settings)
        return 0 if self_check(settings.target, expected) and sent else 1

    signal.signal(signal.SIGTERM, _terminate)
    _wait_for_app(settings.target)
    n = 0
    while True:
        n += 1
        _cycle(n, cycle_plan(events, settings.seed + n), settings)
        self_check(settings.target, expected)  # FAIL is printed in every cycle; the loop goes on
        _pause(settings.pause_s)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
