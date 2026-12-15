#!/bin/sh
set -eu
cd "$(dirname "$0")"
export COMPOSE_PROJECT_NAME="isle-review-$(date +%s)-$$" ISLE_PORT=0
isle_review() { docker compose --profile checks "$@"; }
isle_cleanup() { isle_review down -v --rmi local >/dev/null; }
trap isle_cleanup EXIT
trap 'exit 1' HUP INT TERM
isle_review up --build --wait -d workshop
isle_review exec -T workshop python -m tools.bench
isle_review exec -T workshop python -m unittest discover -v
isle_review exec -T -e ISLE_DISPOSABLE=1 workshop python -m tools.accept
isle_review build browser
isle_review run --no-deps --rm -T browser
isle_review run --no-deps --rm -T -e ISLE_ENGINE=webkit browser
echo 'Isle verification complete'
