#!/bin/sh
# Clean clone check (step 14, S-3): what a reviewer gets from git, not what lies in the working folder.
# Refuses to run on a dirty tree (exit 1), clones HEAD into a new temporary folder, and there runs
# `docker compose up -d --wait`, ./scripts/test.sh, ./scripts/check-simulator.sh under its own
# compose project name and port 18080, so a stack already running on 8080 is not touched.
# The clone differs from the working folder in every property of a reviewer's machine that git does not
# fix: it is made with umask 077 (files readable by the owner only) and core.autocrlf=true (the default
# of Git for Windows), lies in a folder whose name has no Latin letter or digit but a space and
# apostrophes, and gets files that are not in git (the `._*` companions macOS writes, `.DS_Store`).
# The images of the project are removed before and after the run.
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
clone="$tmp/клуб 'Голуби'"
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

step "git clone (umask 077, core.autocrlf=true)" \
  sh -c 'umask 077 && git clone -q -c core.autocrlf=true "$1" "$2"' sh "$root" "$clone"
cd "$clone" || exit 1

# .gitattributes must keep LF in the working tree whatever core.autocrlf says: a script whose first
# line ends with CR does not start.
eol_check() {
  crlf=$(git ls-files --eol | grep -e 'w/crlf' -e 'w/mixed')
  [ -z "$crlf" ] || { echo "$crlf"; return 1; }
}
step "закінчення рядків у клоні" eol_check

# The project name must come from compose.yaml: the name of this folder gives an empty one.
name_check() {
  out=$( (unset COMPOSE_PROJECT_NAME; docker compose config 2>&1) )
  echo "$out" | grep -qx 'name: pigeon-club' || { echo "$out" | sed -n 1,3p; return 1; }
}
step "назва проєкту з compose.yaml" name_check

# Files that are not in git must not reach the images.
for junk in pigeon/._web.py pigeon/core/._race.py simulator/._season.json tests/._conftest.py \
  tests/core/._test_x.py pigeon/.DS_Store tests/core/.DS_Store; do
  printf '\000\005\026\007\377\376' > "$junk" || exit 1
done
# Leftovers of an earlier interrupted run would give this run old data; failure here is not fatal.
# --rmi local: an image left by an earlier run would be started instead of a build from this clone.
docker compose --profile test down -v --remove-orphans --rmi local >/dev/null 2>&1

# Inside an image: the process is not root, and everything under /srv belongs to root, is readable by
# all, writable by the owner only, and every directory can be entered; no file from outside git is there.
srv_check='if [ "$(id -u)" = 0 ]; then echo "процес працює від root"; exit 1; fi
bad=$(find /srv ! -user root -o -perm /022 -o ! -perm -444 -o -type d ! -perm -111 2>&1)
if [ -n "$bad" ]; then echo "$bad"; exit 1; fi
junk=$(find /srv -name "._*" -o -name ".DS_Store")
if [ -n "$junk" ]; then echo "$junk"; exit 1; fi'

step "docker compose up -d --wait" docker compose up -d --wait
step "вміст /srv у контейнері app" docker compose exec -T app sh -c "$srv_check"
step "./scripts/test.sh" ./scripts/test.sh
step "вміст /srv в образі tests" docker compose --profile test run --rm --no-deps tests sh -c "$srv_check"
step "./scripts/check-simulator.sh" ./scripts/check-simulator.sh
echo "check-clean-clone: OK"
