#!/bin/sh
# Clean clone check (step 14, S-3): what a reviewer gets from git, not what lies in the working folder.
# Refuses to run on a dirty tree (exit 1), clones HEAD into a new temporary folder, and there runs
# `docker compose up -d --wait`, ./scripts/test.sh, ./scripts/check-simulator.sh under its own
# compose project name and port 18080, so a stack already running on 8080 is not touched.
# Exit code 0 only when every command gave 0; a failed command stops the script with its own code.
# Simplification: the clone is local, so images already on this machine are reused; it is not a clean
# machine. The first build needs access to the public image registry (see README).
cd "$(dirname "$0")/.." || exit 1
root=$(pwd)

dirty=$(git status --porcelain) || exit $?
if [ -n "$dirty" ]; then
  echo "check-clean-clone: незакомічені зміни; закоміть їх: клон бачить лише те, що є в git" >&2
  echo "$dirty" >&2
  exit 1
fi

tmp=$(mktemp -d) || exit $?
clone="$tmp/pigeon-club"
export COMPOSE_PROJECT_NAME=pigeon-clean-clone
export APP_PORT=18080

cleanup() {
  # Runs on every exit; the exit code of the script is not changed by it.
  if [ -d "$clone" ]; then
    (cd "$clone" && docker compose --profile test down -v --remove-orphans >/dev/null 2>&1)
  fi
  rm -rf "$tmp"
}
trap 'code=$?; cleanup; exit $code' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

step() {
  name=$1
  shift
  echo "check-clean-clone: ==> $name"
  "$@" || {
    code=$?
    echo "check-clean-clone: команда '$name' завершилась з кодом $code" >&2
    exit "$code"
  }
}

step "git clone" git clone -q "$root" "$clone"
cd "$clone" || exit 1
# Leftovers of an earlier interrupted run would give this run old data; failure here is not fatal.
docker compose --profile test down -v --remove-orphans >/dev/null 2>&1

step "docker compose up -d --wait" docker compose up -d --wait
step "./scripts/test.sh" ./scripts/test.sh
step "./scripts/check-simulator.sh" ./scripts/check-simulator.sh
echo "check-clean-clone: OK"
