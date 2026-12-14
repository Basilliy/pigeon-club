#!/bin/sh
# usage: build.sh <context> <target> <tag> [extra docker build args]
ctx=$1; target=$2; tag=$3; shift 3
docker build -q --network host --build-arg HTTPS_PROXY="$HTTPS_PROXY" \
  --build-context python:3.14.11-slim-trixie=docker-image://local/python-proxy:3.14.11-slim-trixie \
  --target "$target" -t "$tag" "$@" "$ctx"
