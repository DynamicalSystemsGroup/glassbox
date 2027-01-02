#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U2): `run.sh reflect` (R6, R8). Runs the reflector (reflect/lean/Reflect.lean, elaborator code run
# in-process: P2 hole 2) in the image and writes reflect/out/*.json. Same container pattern as lean/steps/lib.sh (copied, so
# that a change in the other unit's files cannot break this one): --rm, a glassbox-wp23- name, --network none, the volume
# read-only. lean/ is mounted read-only (U1's SignLoss/Claims.lean is compiled into reflect/.build, not taken from U1's build output); reflect/ is mounted read-only (so a claim file cannot rewrite the reflector source before it compiles; this does not close P2, the claim still shares the process), with reflect/.build as the one writable mount. Never builds or
# fetches Mathlib. Exits 0 only if every record was written.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
IMAGE=${IMAGE:-glassbox-skeleton}
CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}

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

mkdir -p "$SPIKE_DIR/reflect/.build"   # the one writable mount; created once, never removed by the host
wait_for_load || exit 1
docker run --rm --name "glassbox-wp23-reflect-$$" --network none \
  -v "$CACHE_VOLUME:/cache:ro" -v "$SPIKE_DIR/lean:/work/lean:ro" -v "$SPIKE_DIR/reflect:/work/reflect:ro" -v "$SPIKE_DIR/reflect/.build:/work/reflect/.build" \
  -w /work/reflect "$IMAGE" sh /work/reflect/inside/reflect.sh || { echo "reflect: the container run failed" >&2; exit 1; }
# the container staged the records in reflect/.build/out (created inside it); publish them to reflect/out
mkdir -p "$SPIKE_DIR/reflect/out"
rm -f "$SPIKE_DIR/reflect/out/"*.json "$SPIKE_DIR/reflect/out/"*.txt
cp "$SPIKE_DIR/reflect/.build/out/"*.json "$SPIKE_DIR/reflect/.build/out/"*.txt "$SPIKE_DIR/reflect/out/" || { echo "reflect: could not copy the records" >&2; exit 1; }
echo "reflect: records in reflect/out/"
