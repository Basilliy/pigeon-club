#!/bin/sh
# Data survive `down` and `up` (M-4): write, stop everything, start `db` and `app` only, read.
# Never uses `down -v`: that would delete the reviewer's data. Exit code 0 only when both groups are green.
cd "$(dirname "$0")/.." || exit 1

step() {
  name=$1
  shift
  "$@" || {
    code=$?
    echo "check-persistence: step '$name' failed with exit code $code" >&2
    exit "$code"
  }
}

step "down (1)" docker compose --profile test down
step "up db app (1)" docker compose up -d --wait --build db app
step "persist-write" docker compose --profile test run --rm --build --no-deps tests pytest -m persist_write tests/persistence
step "down (2)" docker compose --profile test down
step "up db app (2)" docker compose up -d --wait db app
step "persist-read" docker compose --profile test run --rm --no-deps tests pytest -m persist_read tests/persistence
echo "check-persistence: OK"
