"""Sending events with retries and the self-check against the expected results (plan, step 11)."""

import http.client
import json
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import quote

TIMEOUT_S = 5  # per request (R-9: the application answers within 5 s or says 503)
RETRY_LINE_EVERY = 10  # SIM RETRY on the first failure and then once per 10 attempts


@dataclass(frozen=True)
class SendOutcome:
    rejected: bool  # the application answered 4xx: the event is not sent again
    code: int  # the last HTTP status
    status: str  # `status` of the body: accepted, duplicate, conflict ("" if there is none)
    attempts: int


def _text(event: Mapping[str, Any]) -> str:
    return json.dumps(event, sort_keys=True)


def _body_status(payload: bytes) -> str:
    try:
        body = json.loads(payload)
    except ValueError:
        return ""
    status = body.get("status") if isinstance(body, dict) else None
    return status if isinstance(status, str) else ""


def send_event(target: str, event: Mapping[str, Any], retry_pause_s: float) -> SendOutcome:
    """POST one event. Network error, timeout and 5xx: the same request again, without a limit.

    2xx ends the call; 4xx ends it too and the event is not repeated.
    """
    request_body = json.dumps(event).encode()
    attempts = 0
    while True:
        attempts += 1
        request = urllib.request.Request(
            f"{target.rstrip('/')}/events",
            data=request_body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
                code, payload = response.status, response.read()
        except urllib.error.HTTPError as err:
            code, payload = err.code, err.read()
            err.close()
            if 400 <= code < 500:
                print(f"SIM REJECTED status={code} event={_text(event)}", flush=True)
                return SendOutcome(True, code, _body_status(payload), attempts)
            reason = f"status={code}"
        except (OSError, http.client.HTTPException) as err:  # refused, reset, timeout, no answer
            reason = f"{type(err).__name__}"
        else:
            status = _body_status(payload)
            if status == "conflict":
                print(
                    f"SIM CONFLICT event={_text(event)} "
                    "hint=the database holds data of another version of the season; "
                    "clean database: docker compose down -v",
                    flush=True,
                )
            return SendOutcome(False, code, status, attempts)
        if attempts % RETRY_LINE_EVERY == 1:
            print(f"SIM RETRY attempt={attempts} reason={reason} event={_text(event)}", flush=True)
        time.sleep(retry_pause_s)


def _fetch(target: str, race_id: str) -> list[tuple[str, Decimal]] | str:
    """Ring and speed of every row of the answer, or a text that says why there are none."""
    url = f"{target.rstrip('/')}/races/{quote(race_id, safe='')}/results"
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
            payload = response.read()
    except urllib.error.HTTPError as err:
        text = f"status {err.code} {err.read().decode(errors='replace')}"
        err.close()
        return text
    except (OSError, http.client.HTTPException) as err:
        return f"error {type(err).__name__}: {err}"
    try:
        rows = json.loads(payload, parse_float=Decimal, parse_int=Decimal)
        return [(str(r["ring"]), Decimal(r["speed_m_per_min"])) for r in rows]
    except (ValueError, TypeError, KeyError):
        return f"unreadable answer {payload.decode(errors='replace')[:200]}"


def _show(rows: Sequence[tuple[str, Decimal]]) -> str:
    return json.dumps([[ring, str(speed)] for ring, speed in rows])


def self_check(target: str, expected: Mapping[str, Sequence[Mapping[str, Any]]]) -> bool:
    """Reads the results of every race and compares with `expected`.

    The same length, the same rings in the same order, speeds equal as numbers.
    """
    ok = True
    for race_id, rows in expected.items():
        want = [(str(r["ring"]), Decimal(str(r["speed_m_per_min"]))) for r in rows]
        got = _fetch(target, race_id)
        if got != want:
            shown = _show(got) if isinstance(got, list) else got
            line = f"SIM CHECK FAIL race={race_id} expected={_show(want)} actual={shown}"
            print(line, flush=True)
            ok = False
    if ok:
        print(f"SIM CHECK PASS races={len(expected)}", flush=True)
    return ok
