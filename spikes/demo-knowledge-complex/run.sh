#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25): the dispatcher. `run.sh <target> [args]` runs the one file
# spikes/demo-knowledge-complex/<dir>/steps/<target>.sh found by a glob, so a unit adds a target by adding a file in its
# own directory and edits no other unit's file. Copied from spikes/demo-sign-loss/run.sh (WP23) and re-tested in
# tests/test_runsh.py. Bash 3.2 compatible.
set -eu
SPIKE_DIR=$(cd "$(dirname "$0")" && pwd)
REPO_ROOT=$(cd "$SPIKE_DIR/../.." && pwd)
export SPIKE_DIR REPO_ROOT
# Every name the spike creates starts `glassbox-`; the volume is only ever mounted read-only; containers are --rm.
export IMAGE=glassbox-skeleton
export CACHE_VOLUME=glassbox-skeleton-mathlib

target=${1:-}
if [ -z "$target" ] || [ "$target" = "-h" ] || [ "$target" = "--help" ]; then
  echo "usage: run.sh <target> [args]"
  echo "targets found:"
  for f in "$SPIKE_DIR"/*/steps/*.sh; do
    [ -e "$f" ] && echo "  $(basename "$f" .sh)   ($(basename "$(dirname "$(dirname "$f")")"))"
  done
  [ -n "$target" ] && exit 0
  exit 2
fi
shift

found=""
count=0
for f in "$SPIKE_DIR"/*/steps/"$target".sh; do
  if [ -e "$f" ]; then found=$f; count=$((count + 1)); fi
done
if [ "$count" -eq 0 ]; then echo "run.sh: no target named '$target' (no <dir>/steps/$target.sh)" >&2; exit 2; fi
if [ "$count" -gt 1 ]; then echo "run.sh: target '$target' is ambiguous: more than one <dir>/steps/$target.sh" >&2; exit 2; fi

exec bash "$found" "$@"
