#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U1): sourced by lean.sh and lean-negative.sh. Bash 3.2 compatible.
# SIGNLOSS_LEAN_DIR overrides the directory mounted as /work/lean (the test points it at a temporary copy).
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
IMAGE=${IMAGE:-glassbox-skeleton}
CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
LEAN_DIR=${SIGNLOSS_LEAN_DIR:-$SPIKE_DIR/lean}

# The machine is shared and the CI fix has priority: wait while the 1-minute load average is above 40 (at most 30 minutes).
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

# in_container NAME SCRIPT: one container at a time: --rm, glassbox-wp23- name, no network, the volume read-only. lean/ is
# mounted, but the scripts, the trusted statements, the comparer and the claim sources are mounted READ-ONLY on top of it:
# only .lake/ (build and state outputs) and captures/ are writable. The export directory .exports/ is hidden behind an empty
# tmpfs: no container that runs claim code can see it, let alone write it.
in_container() {
  CONTAINER="glassbox-wp23-$1-$$"
  for p in "$LEAN_DIR/.lake" "$LEAN_DIR/captures"; do
    if [ -L "$p" ]; then echo "lean: $p is a symlink: refusing to mount it writable" >&2; return 1; fi
  done
  mkdir -p "$LEAN_DIR/trusted" "$LEAN_DIR/compare" "$LEAN_DIR/negative" "$LEAN_DIR/captures" "$LEAN_DIR/.lake" "$LEAN_DIR/.exports"
  # lean/ itself is READ-ONLY: a claim cannot rewrite test_lean.sh, lakefile.toml, .gitignore or create a top-level file.
  # Only .lake/ and captures/ are writable on top of it.
  docker run --rm --name "$CONTAINER" --network none ${SIGNLOSS_TIMEOUT:+-e SIGNLOSS_TIMEOUT="$SIGNLOSS_TIMEOUT"} \
    -v "$CACHE_VOLUME:/cache:ro" -v "$LEAN_DIR:/work/lean:ro" \
    -v "$LEAN_DIR/.lake:/work/lean/.lake" -v "$LEAN_DIR/captures:/work/lean/captures" --tmpfs /work/lean/.exports \
    -v "$LEAN_DIR/inside:/work/lean/inside:ro" -v "$LEAN_DIR/steps:/work/lean/steps:ro" \
    -v "$LEAN_DIR/trusted:/work/lean/trusted:ro" -v "$LEAN_DIR/compare:/work/lean/compare:ro" \
    -v "$LEAN_DIR/SignLoss:/work/lean/SignLoss:ro" -v "$LEAN_DIR/negative:/work/lean/negative:ro" \
    -w /work/lean "$IMAGE" sh "/work/lean/inside/$2"
}

# assert_exited NAME: the container of in_container NAME no longer exists (so no process that claim code started in it is
# alive: --rm removed its PID namespace). Stage two must not start otherwise.
assert_exited() {
  if [ -n "$(docker ps -a -q --filter "name=^glassbox-wp23-$1-$$\$")" ]; then
    echo "lean: the $1 container is still present: refusing to start the export stage" >&2
    return 1
  fi
}

# export_container NAME SCRIPT OUTDIR [-v MOUNT]... -- [-e VAR=VALUE]...: a STAGE-TWO container, started only after stage one
# has exited. It mounts the volume, the read-only scripts, and ONE writable output directory (/work/out); nothing else is
# writable, and it never mounts lean/ as a whole. The claim export container mounts only the compiled claim modules, read-only.
export_container() {
  name=$1; script=$2; outdir=$3; shift 3
  docker run --rm --name "glassbox-wp23-$name-$$" --network none ${SIGNLOSS_TIMEOUT:+-e SIGNLOSS_TIMEOUT="$SIGNLOSS_TIMEOUT"} \
    -v "$CACHE_VOLUME:/cache:ro" -v "$LEAN_DIR/inside:/work/lean/inside:ro" -v "$outdir:/work/out" \
    "$@" -w /work "$IMAGE" sh "/work/lean/inside/$script"
}
