#!/bin/sh
# One season of the simulator against the running app (step 11, M-1, M-3).
# The exit code is the exit code of the simulator: 0 only on `SIM CHECK PASS races=4`.
cd "$(dirname "$0")/.." || exit 1

docker compose up -d --wait --build db app || exit $?
docker compose run --rm --build -e SIM_INTERVAL_MS=0 simulator once
