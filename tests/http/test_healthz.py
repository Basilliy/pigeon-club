import os
import subprocess
import sys
from collections.abc import Callable

import httpx

from pigeon.storage import PostgresStorage, Storage, StorageUnavailable


class DownStorage:
    """Storage that reports 'unavailable' for every call."""

    def ping(self) -> None:
        raise StorageUnavailable


def test_healthz_ok(serve: Callable[[Storage], str], pg_storage: PostgresStorage) -> None:  # T1.1
    r = httpx.get(serve(pg_storage) + "/healthz")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"status": "ok"}


def test_healthz_unavailable(serve: Callable[[Storage], str]) -> None:  # T1.2
    r = httpx.get(serve(DownStorage()) + "/healthz")
    assert r.status_code == 503
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"status": "unavailable"}


def test_missing_config_exits_with_config_error() -> None:  # T1.3
    env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "PORT")}
    p = subprocess.run(
        [sys.executable, "-m", "pigeon"], env=env, capture_output=True, text=True, timeout=30
    )
    assert p.returncode != 0
    assert "config_error" in p.stdout + p.stderr


def test_unknown_path_and_wrong_method(serve: Callable[[Storage], str]) -> None:  # T1.4
    base = serve(DownStorage())  # no storage call is made for either request
    r = httpx.get(base + "/nope")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"error": "not_found"}
    r = httpx.post(base + "/healthz")
    assert r.status_code == 405
    assert r.headers["content-type"] == "application/json"
    assert r.json() == {"error": "method_not_allowed"}
