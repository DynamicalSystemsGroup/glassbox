#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U7): step `all` (R7). Runs every unit's steps one after the other (one heavy container at a time), each through run.sh
# with its own time bound, and prints one line per step (exit status and seconds) and the total. It does NOT run `image-build` or `cache-get`:
# those fetch release content and are run only with approval (the log records them from U1's unit log). Exit 0 only if every step exits 0 and
# the total is within ALL_TOTAL_BOUND seconds (default 3600, the "one hour warm" of R7); exit 1 if a step exits non-zero, exit 3 if all pass but
# the total is over the bound (a slow host is a finding, not a broken step). Each step is killed with its children when its bound passes or
# this script is interrupted: the pids are those this script started (read by `pgrep -P` from them, never by name), and a container is
# removed only if its name is glassbox-<something>-<one of those pids>.
# env: ALL_STEPS (space-separated step names, default below), ALL_STEP_BOUND (seconds per step, default 5400), ALL_TOTAL_BOUND (default 3600),
#      ALL_RECORDED_SECONDS (the total the log records: the script prints the deviation against R3's tolerance of 25 percent warm, 50 cold).
# Bash 3.2 compatible (the host may be macOS): no `timeout`, no associative arrays.
set -u
DEFAULT_STEPS="env-check-planted install-pinned-planted env-check beam-name rows rows-planted all-staging no-status-parse faults passthrough server-test pool smoke planted-claims real-plants statement-binding containment-test library-process no-model b9-separation unconfirmed-walk real-claim hygiene findings-cite"
STEPS=${ALL_STEPS:-$DEFAULT_STEPS}
STEP_BOUND=${ALL_STEP_BOUND:-5400}
TOTAL_BOUND=${ALL_TOTAL_BOUND:-3600}
RUNNER="$SPIKE_DIR/run.sh"
current=""
watcher=""

descendants() { # $1: pid; prints the pid and every descendant of it
  local p=$1 c
  echo "$p"
  for c in $(pgrep -P "$p" 2>/dev/null); do descendants "$c"; done
}

stop_tree() { # $1: the pid of a step this script started
  local pids p n
  pids=$(descendants "$1")
  for p in $pids; do kill "$p" 2>/dev/null || true; done
  sleep 2
  for p in $pids; do kill -9 "$p" 2>/dev/null || true; done
  for n in $(docker ps --format '{{.Names}}' 2>/dev/null); do
    for p in $pids; do
      case "$n" in glassbox-*-"$p") docker rm -f "$n" >/dev/null 2>&1 || true ;; esac
    done
  done
}

stop_watcher() { # the watcher is a subshell with a `sleep` child: stop both
  local p
  [ -n "$watcher" ] || return 0
  for p in $(descendants "$watcher"); do kill "$p" 2>/dev/null || true; done
  wait "$watcher" 2>/dev/null
  watcher=""
}

staged=""
export GLASSBOX_NO_LOG=1 # a step that would append to a tracked log (beam-name) writes nothing when run by `all`
on_exit() {
  stop_watcher
  if [ -n "$current" ] && kill -0 "$current" 2>/dev/null; then stop_tree "$current"; fi
  # the results file is removed only if THIS script made it
  if [ -n "$staged" ]; then rm -f "$staged"; fi
}
trap on_exit EXIT
trap 'echo "all: interrupted" >&2; exit 130' INT TERM

# `env-check` reads results/cache-get.txt, the untracked output of `cache-get` (a fetch), so a clean checkout lacks it. The tracked copy of U1's
# run is results/u1/cache-get.txt: stage it byte for byte, with no fetch, and say so. If neither exists nothing is staged and `env-check` fails.
res=${RESULTS_DIR:-$SPIKE_DIR/results}
if [ ! -e "$res/cache-get.txt" ] && [ -e "$res/u1/cache-get.txt" ]; then
  cat "$res/u1/cache-get.txt" > "$res/cache-get.txt" && staged="$res/cache-get.txt"
  echo "all: results/cache-get.txt absent; staged from the tracked copy results/u1/cache-get.txt (no fetch); it is removed when all ends"
elif [ ! -e "$res/cache-get.txt" ]; then
  echo "all: neither results/cache-get.txt nor the tracked copy results/u1/cache-get.txt exists; nothing staged, env-check will fail"
fi

total_start=$(date +%s)
n=0
bad=0
summary=""
for step in $STEPS; do
  n=$((n + 1))
  echo "== all: step $n: run.sh $step"
  start=$(date +%s)
  bash "$RUNNER" "$step" &
  current=$!
  ( sleep "$STEP_BOUND"; echo "all: step $step passed its bound of ${STEP_BOUND}s, stopping it" >&2; kill "$current" 2>/dev/null ) &
  watcher=$!
  wait "$current"
  rc=$?
  stop_watcher
  if kill -0 "$current" 2>/dev/null; then stop_tree "$current"; fi
  current=""
  secs=$(( $(date +%s) - start ))
  summary="$summary
run.sh $step: exit $rc, ${secs}s"
  if [ "$rc" -ne 0 ]; then bad=$((bad + 1)); fi
done
total=$(( $(date +%s) - total_start ))
echo "== all: summary"
echo "$summary" | sed '/^$/d'
echo "all: $n step(s), $bad with a non-zero exit, total ${total}s (bound ${TOTAL_BOUND}s)"
if [ -n "${ALL_RECORDED_SECONDS:-}" ]; then
  awk -v now="$total" -v was="$ALL_RECORDED_SECONDS" 'BEGIN { d = (now - was) * 100.0 / was; printf "all: against the recorded %ds: %+.0f percent (R3 tolerance: 25 percent warm, 50 percent cold)\n", was, d }'
fi
if [ "$bad" -ne 0 ]; then echo "all: FAIL"; exit 1; fi
if [ "$total" -gt "$TOTAL_BOUND" ]; then echo "all: every step passed but the total is over the bound"; exit 3; fi
echo "all: ok"
