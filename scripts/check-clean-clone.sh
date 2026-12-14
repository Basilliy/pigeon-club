#!/bin/sh
# Clean clone check (step 14, S-3): what a reviewer gets from git, not what lies in the working folder.
# Refuses to run on a dirty tree (exit 1), clones HEAD into a new temporary folder, and there runs
# `docker compose up -d --wait`, ./scripts/test.sh, ./scripts/check-simulator.sh under its own
# compose project name and port 18080, so a stack already running on 8080 is not touched.
# The clone is made with umask 077 (its files are readable by the owner only), the strictest case a
# reviewer can have; the images of the project are removed before and after the run.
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
    (cd "$clone" && docker compose --profile test down -v --remove-orphans --rmi local >/dev/null 2>&1)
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

# umask 077: the files of the clone are readable by their owner only, the strictest case a reviewer can have.
step "git clone (umask 077)" sh -c 'umask 077 && git clone -q "$1" "$2"' sh "$root" "$clone"
cd "$clone" || exit 1
# Leftovers of an earlier interrupted run would give this run old data; failure here is not fatal.
# --rmi local: an image left by an earlier run would be started instead of a build from this clone.
docker compose --profile test down -v --remove-orphans --rmi local >/dev/null 2>&1

# Inside an image: the process is not root, and everything under /srv belongs to root, is readable by
# all, writable by the owner only, and every directory can be entered.
perm_check='if [ "$(id -u)" = 0 ]; then echo "процес працює від root"; exit 1; fi
bad=$(find /srv ! -user root -o -perm /022 -o ! -perm -444 -o -type d ! -perm -111 2>&1)
if [ -n "$bad" ]; then echo "$bad"; exit 1; fi'

step "docker compose up -d --wait" docker compose up -d --wait
step "права файлів у контейнері app" docker compose exec -T app sh -c "$perm_check"
step "./scripts/test.sh" ./scripts/test.sh
step "права файлів в образі tests" docker compose --profile test run --rm --no-deps tests sh -c "$perm_check"
step "./scripts/check-simulator.sh" ./scripts/check-simulator.sh
echo "check-clean-clone: OK"
