#!/bin/sh
# Images exist for amd64 and arm64, our images build for both, no external addresses in code (M-5, M-6).
#
# Exit code: 1 if there is any "ПРОВАЛ"; else 2 if there is any "НЕ ПЕРЕВІРЕНО"; else 0.
# Code 2 is not a success: every "НЕ ПЕРЕВІРЕНО" line must be repeated on the candidate's machine.
#
#   ./scripts/check-platforms.sh              all checks (needs Docker and the network)
#   ./scripts/check-platforms.sh --self-test  decision functions only, no Docker, no network
#
# Optional: CHECK_PLATFORMS_BUILD_ARGS is added as is to every `docker buildx build` (extra flags).
# A successful build under emulation does not prove the app runs on that platform: see the README table.

# The only external images allowed in compose and in FROM lines (tech spec, 2.7).
ALLOWED_IMAGES="python:3.14.11-slim-trixie postgres:18.7-trixie"
PLATFORMS="linux/amd64 linux/arm64"

# --- decision functions (pure: text in, text out; no Docker) ---

# stdin: text of `imagetools inspect` or `buildx inspect`; stdout: one platform per line.
platform_tokens() {
  sed -n 's/^[[:space:]]*Platforms\{0,1\}:[[:space:]]*//p' | tr ',' '\n' |
    sed 's/^[[:space:]]*//; s/[[:space:]]*\*\{0,1\}[[:space:]]*$//' | grep -v '^$'
}

# $1 text, $2 platform. A platform is present if a value is exactly it or starts with "it/" (a variant:
# linux/arm64/v8). A prefix match on "linux/arm" would find linux/arm/v7, an exact match would miss /v8.
has_platform() {
  printf '%s\n' "$1" | platform_tokens | grep -qE "^$2(/[^[:space:]]+)?\$"
}

# $1 text of a manifest; stdout: the platforms of PLATFORMS that it lacks, space separated.
missing_platforms() {
  out=""
  for p in $PLATFORMS; do
    has_platform "$1" "$p" || out="${out:+$out }$p"
  done
  printf '%s\n' "$out"
}

# $1 error text of `imagetools inspect` / `pull`; stdout: rate | fail | unavailable. First rule that matches wins.
classify_error() {
  t=$(printf '%s' "$1" | tr 'A-Z' 'a-z')
  case $t in
    *429*|*"too many requests"*|*toomanyrequests*) echo rate ;;
    *"not found"*|*"manifest unknown"*|*denied*|*unauthorized*|*authorization*) echo fail ;;
    *"failed to do request"*|*timeout*|*"no such host"*|*"connection refused"*|*"network is unreachable"*|*502*|*503*|*504*) echo unavailable ;;
    *) echo fail ;;
  esac
}

# $1 number of failures, $2 number of "not verified"; stdout: exit code.
summary_code() {
  if [ "$1" -gt 0 ]; then echo 1; elif [ "$2" -gt 0 ]; then echo 2; else echo 0; fi
}

# --- self-test (T12.1, T12.6, T12.7) ---

expect() {
  if [ "$2" = "$3" ]; then echo "  ok   $1"; else echo "  FAIL $1: got '$2', want '$3'"; SELF_FAILED=1; fi
}

self_test() {
  SELF_FAILED=0
  AMD='  Platform:    linux/amd64'
  ARM='  Platform:    linux/arm64/v8'
  V7='  Platform:    linux/arm/v7'
  UNK='  Platform:    unknown/unknown'
  expect "T12.1 only amd64" "$(missing_platforms "$(printf '%s\n%s\n' "$AMD" "$UNK")")" "linux/arm64"
  expect "T12.1 amd64 and arm/v7" "$(missing_platforms "$(printf '%s\n%s\n' "$AMD" "$V7")")" "linux/arm64"
  expect "T12.1 amd64 and arm64/v8" "$(missing_platforms "$(printf '%s\n%s\n' "$AMD" "$ARM")")" ""
  expect "T12.1 only arm64/v8" "$(missing_platforms "$(printf '%s\n' "$ARM")")" "linux/amd64"
  expect "T12.1 buildx inspect line" "$(missing_platforms 'Platforms:        linux/amd64*, linux/amd64/v2, linux/arm64')" ""
  expect "T12.1 builder without arm64" "$(has_platform 'Platforms:        linux/amd64, linux/amd64/v2, linux/amd64/v3, linux/amd64/v4' linux/arm64 && echo yes || echo no)" no
  expect "T12.6 429 from mirror" "$(classify_error 'ERROR: unexpected status from HEAD request to https://mirror.gcr.io/v2/library/python/manifests/0.0.0-nope: 429 Too Many Requests')" rate
  expect "T12.6 toomanyrequests" "$(classify_error 'toomanyrequests: You have reached your pull rate limit.')" rate
  expect "T12.6 not found" "$(classify_error 'ERROR: docker.io/library/python:0.0.0-nope: not found')" fail
  expect "T12.6 access denied" "$(classify_error 'ERROR: pull access denied, repository does not exist or may require authorization: server message: insufficient_scope: authorization failed')" fail
  expect "T12.6 failed to do request" "$(classify_error 'ERROR: failed to do request: Head "https://registry.invalid/v2/library/python/manifests/3": Forbidden')" unavailable
  expect "T12.6 429 wins over failed to do request" "$(classify_error 'ERROR: failed to do request: Head "https://r/v2/p/manifests/3": 429 Too Many Requests')" rate
  expect "T12.6 not found wins over timeout" "$(classify_error 'ERROR: p:3: not found (after a timeout)')" fail
  expect "T12.6 unknown text" "$(classify_error 'ERROR: щось невідоме')" fail
  expect "T12.7 fail and unverified" "$(summary_code 1 1)" 1
  expect "T12.7 only unverified" "$(summary_code 0 1)" 2
  expect "T12.7 all found" "$(summary_code 0 0)" 0
  return "$SELF_FAILED"
}

case "$1" in
  --self-test) self_test; exit $? ;;
  "") ;;
  *) echo "usage: $0 [--self-test]" >&2; exit 64 ;;
esac

# --- checks (need Docker) ---

cd "$(dirname "$0")/.." || exit 1
FAILS=0
UNVERIFIED=0
TMP=$(mktemp -d) || exit 1
trap 'rm -rf "$TMP"' EXIT INT TERM

fail() { FAILS=$((FAILS + 1)); echo "ПРОВАЛ: $*"; }
unverified() { UNVERIFIED=$((UNVERIFIED + 1)); echo "НЕ ПЕРЕВІРЕНО: $*"; }
one_line() { printf '%s' "$1" | tr '\n' ' ' | sed 's/[[:space:]]*$//'; }

# $1 image, $2 error text of a registry command: counts a failure or a "not verified" by classify_error.
registry_error() {
  text=$(one_line "$2")
  case $(classify_error "$text") in
    rate) unverified "реєстр обмежив запити (429) для $1" ;;
    unavailable) unverified "реєстр недоступний для $1: $text" ;;
    *) fail "$1: $text" ;;
  esac
}

# 1a. External images: `image:` of compose services (those without `build`) and FROM lines (not stage names).
IMAGES="$TMP/images"
: > "$IMAGES"
if ! compose_out=$(env -i PATH="$PATH" HOME="$HOME" docker compose --env-file /dev/null --profile test config 2>&1); then
  fail "docker compose config без .env і без змінних середовища: $(one_line "$compose_out")"
else
  printf '%s\n' "$compose_out" | sed -n 's/^    image:[[:space:]]*//p' >> "$IMAGES"
fi
DOCKERFILES=$(find . \( -path ./.git -o -path ./docs -o -path ./scratch \) -prune -o -name 'Dockerfile*' -type f -print)
for df in $DOCKERFILES; do
  stages=" "
  while read -r kw image rest; do
    [ "$(printf '%s' "$kw" | tr 'a-z' 'A-Z')" = FROM ] || continue
    case $image in -*) fail "$df: FROM з прапорцем не розбирається ($image)"; continue ;; esac
    case "$stages" in *" $image "*) ;; *) [ "$image" = scratch ] || echo "$image" >> "$IMAGES" ;; esac
    name=$(printf '%s' "$rest" | tr 'A-Z' 'a-z' | sed -n 's/^as[[:space:]]\{1,\}//p')
    [ -n "$name" ] && stages="$stages$name "
  done < "$df"
done
sort -u "$IMAGES" -o "$IMAGES"

# 1b. Each external image: allowed, has both platforms (one `imagetools inspect`, no repeats), pulls without login (T12.5).
while read -r image; do
  case " $ALLOWED_IMAGES " in
    *" $image "*) ;;
    *) fail "$image: поза списком дозволених образів ($ALLOWED_IMAGES)"; continue ;;
  esac
  if out=$(docker buildx imagetools inspect "$image" 2>&1); then
    missing=$(missing_platforms "$out")
    if [ -n "$missing" ]; then
      fail "$image: немає платформи $missing"
    else
      echo "OK: $image: $(printf '%s\n' "$out" | platform_tokens | grep -E '^linux/(amd64|arm64)(/|$)' | tr '\n' ' ' | sed 's/ $//')"
    fi
  else
    registry_error "$image" "$out"
  fi
  mkdir -p "$TMP/docker-config"
  if out=$(docker --config "$TMP/docker-config" pull -q "$image" 2>&1); then
    echo "OK: $image: завантажується без облікового запису"
  else
    registry_error "$image" "$out"
  fi
done < "$IMAGES"

# 2. Our own images: one build per platform, separate commands. Without a builder for the platform: not verified.
builder_platforms=$(docker buildx inspect 2>&1)
for df in $DOCKERFILES; do
  for p in $PLATFORMS; do
    if ! has_platform "$builder_platforms" "$p"; then
      unverified "немає емуляції для $p"
      continue
    fi
    tag="check-platforms:$(printf '%s' "$p" | tr '/' '-')"
    # shellcheck disable=SC2086 # extra flags are meant to be split
    if out=$(docker buildx build --platform "$p" -f "$df" -t "$tag" $CHECK_PLATFORMS_BUILD_ARGS "$(dirname "$df")" 2>&1); then
      echo "OK: збирання $df для $p"
      docker rmi "$tag" > /dev/null 2>&1
    else
      # Only the final "ERROR" lines are classified: hashes in the full log could look like "503".
      errors=$(printf '%s\n' "$out" | grep '^ERROR' | tail -n 3)
      [ -n "$errors" ] || errors=$(printf '%s\n' "$out" | tail -n 3)
      if [ "$(classify_error "$errors")" = rate ]; then
        unverified "реєстр обмежив запити (429) для збирання $df для $p"
      else
        fail "збирання $df для $p: $(one_line "$errors")"
      fi
    fi
  done
done

# 3. External addresses in the code of the app, the simulator and the page: only hosts `app` and `localhost`.
found=$(grep -rInoE --exclude-dir=__pycache__ 'https?://[^[:space:]"'"'"'<>)]*' pigeon simulator 2> /dev/null |
  grep -vE '://(app|localhost)([:/]|$)')
if [ -n "$found" ]; then
  printf '%s\n' "$found" | while read -r line; do echo "ПРОВАЛ: зовнішня адреса в коді: $line"; done
  FAILS=$((FAILS + $(printf '%s\n' "$found" | wc -l)))
else
  echo "OK: зовнішніх адрес у коді немає"
fi

echo "check-platforms: провалів $FAILS, не перевірено $UNVERIFIED"
exit "$(summary_code "$FAILS" "$UNVERIFIED")"
