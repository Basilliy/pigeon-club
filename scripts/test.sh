#!/bin/sh
# All checks: ruff, mypy, pytest in the `tests` container against `test-db`.
# Exit code 0 only when all three are green.
cd "$(dirname "$0")/.." || exit 1
docker compose --profile test run --rm --build tests sh -c 'ruff check . && mypy && pytest'
code=$?
docker compose --profile test rm -sf test-db >/dev/null 2>&1
exit "$code"
