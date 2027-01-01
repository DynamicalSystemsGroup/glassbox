#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7): the dispatcher. `run.sh <step> [args]` runs the one file
# spikes/walking-skeleton/<dir>/steps/<step>.sh found by a glob, so a unit adds a step by adding a file in its own
# directory and edits no other unit's file. Owned by U1. Bash 3.2 compatible (the host may be macOS).
set -eu
SPIKE_DIR=$(cd "$(dirname "$0")" && pwd)
REPO_ROOT=$(cd "$SPIKE_DIR/../.." && pwd)
export SPIKE_DIR REPO_ROOT
export RESULTS_DIR="$SPIKE_DIR/results"
# Every name the spike creates starts `glassbox-`; the cache volume survives a run, everything else is removed with --rm.
export IMAGE=glassbox-skeleton
export CACHE_VOLUME=glassbox-skeleton-mathlib

step=${1:-}
if [ -z "$step" ] || [ "$step" = "-h" ] || [ "$step" = "--help" ]; then
  echo "usage: run.sh <step> [args]"
  echo "steps found:"
  for f in "$SPIKE_DIR"/*/steps/*.sh; do
    [ -e "$f" ] && echo "  $(basename "$f" .sh)   ($(basename "$(dirname "$(dirname "$f")")"))"
  done
  [ -n "$step" ] && exit 0
  exit 2
fi
shift

found=""
count=0
for f in "$SPIKE_DIR"/*/steps/"$step".sh; do
  if [ -e "$f" ]; then found=$f; count=$((count + 1)); fi
done
if [ "$count" -eq 0 ]; then echo "run.sh: no step named '$step' (no <dir>/steps/$step.sh)" >&2; exit 2; fi
if [ "$count" -gt 1 ]; then echo "run.sh: step '$step' is ambiguous: more than one <dir>/steps/$step.sh" >&2; exit 2; fi

mkdir -p "$RESULTS_DIR"
exec bash "$found" "$@"
