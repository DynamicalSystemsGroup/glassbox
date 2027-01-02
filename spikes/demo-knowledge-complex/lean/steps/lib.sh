#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U2): sourced by lean.sh. Bash 3.2 compatible. Adapted from WP23's lean/steps/lib.sh (copied and
# re-tested here, not imported).
# KC_LEAN_DIR overrides the directory mounted as /work/lean (the test points it at a scratch copy).
STEPS_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SPIKE_DIR=${SPIKE_DIR:-$(cd "$STEPS_DIR/../.." && pwd)}
IMAGE=${IMAGE:-glassbox-skeleton}
CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
LEAN_DIR=${KC_LEAN_DIR:-$SPIKE_DIR/lean}
. "$SPIKE_DIR/hygiene/policy.sh"     # policy_docker_run: the one mount policy (R10)
MATHLIB_PIN=b19a33db3379b26e9dd8e640ee93c4f0548fca0a
LEAN_PIN="Lean (version 4.37.0"
LIMIT=${KC_LEAN_TIMEOUT:-600}       # seconds per Lean process inside the container
HARD=$((LIMIT * 8 + 120))           # seconds for a whole container, enforced from the host

# out_bad_entries OUT: prints every entry of a container's output directory that the host must not read: anything that is not a
# regular file or a directory (a symlink, dangling or not, fifo, socket, device; `find` does not follow links), a directory
# outside OUT/build, and any failure to look (no OUT/build). Empty output means the tree is plain files.
out_bad_entries() {
  { find "$1" ! -type f ! -type d; find "$1/build" ! -type f ! -type d
    find "$1" -mindepth 1 -type d ! -path "$1/build" ! -path "$1/build/*"; } 2>&1
}

# The machine is shared: wait while the 1-minute load average is above 40 (at most 30 minutes).
wait_for_load() {
  waited=0
  while :; do
    load=$(uptime | sed 's/.*load averages*: *//' | awk '{gsub(",", "", $1); print int($1)}')
    [ "${load:-0}" -le 40 ] && return 0
    [ "$waited" -ge 1800 ] && { echo "load average still $load after 30 minutes: not starting Lean" >&2; return 1; }
    echo "load average $load > 40: waiting" >&2
    sleep 30; waited=$((waited + 30))
  done
}

# Containers this run started, recorded so that exactly those (and nothing else) are stopped on exit.
NAMES_FILE=
CHILD_PIDS=
cleanup() {
  for p in $CHILD_PIDS; do kill "$p" 2>/dev/null; done
  if [ -n "$NAMES_FILE" ] && [ -f "$NAMES_FILE" ]; then
    while read -r n; do [ -n "$n" ] && docker rm -f "$n" >/dev/null 2>&1; done < "$NAMES_FILE"
  fi
  [ -n "${SCR:-}" ] && rm -rf "$SCR"
}

# run_container NAME SCRIPT [policy request options: --mount SRC DST MODE, --env K=V]: one container, launched only through
# policy_docker_run (hygiene/policy.sh), which writes --rm --pull never --network none --read-only ..., named glassbox-kc-*. The
# Mathlib volume is read-only. The sources (LEAN_DIR) are read-only. The host-written inputs (/in) are read-only. The only
# writable mount is this container's own scratch (/out): the host copies and hashes from it. Nothing trusted is mounted
# writably. A host-side watchdog removes the container if it outlives HARD seconds.
run_container() {
  name="glassbox-kc-$1-$$"; script=$2; shift 2
  echo "$name" >> "$NAMES_FILE"
  policy_docker_run --scratch-id "${SCR_ID:-}" --name "$name" --image "$IMAGE" --workdir /work \
    --env KC_LEAN_TIMEOUT="$LIMIT" \
    --mount "$CACHE_VOLUME" /cache ro --mount "$LEAN_DIR" /work/lean ro "$@" \
    -- sh "/work/lean/inside/$script" &
  dpid=$!
  ( sleep "$HARD"; docker rm -f "$name" >/dev/null 2>&1 ) >/dev/null 2>&1 &
  wpid=$!
  CHILD_PIDS="$dpid $wpid"
  wait "$dpid"; crc=$?
  # the watchdog's own sleep is a child of it: stop that too, or it outlives this script holding its output pipe
  pkill -P "$wpid" 2>/dev/null; kill "$wpid" 2>/dev/null; wait "$wpid" 2>/dev/null
  CHILD_PIDS=
  return "$crc"
}
